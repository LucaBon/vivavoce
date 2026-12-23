"""Streaming services that turn up after start-up (``localvoice/services.py``).

A music server answers for its players before its plugins have registered.
The list used to be read once, so a house that switched everything on together
had no streaming until somebody restarted the app.
"""

import threading

import pytest

import services
from conftest import FakeTransport
from lms import LMSClient, LMSRefused, LMSUnreachable
from player.resilience import BREAKER_THRESHOLD
from services import ASK_AGAIN, ASK_AT_MOST, Offered, ask_again, watch


class Booting(FakeTransport):
    """A music server whose apps menu is whatever ``apps`` says today."""

    apps = ()
    error = None

    def __call__(self, params):
        self.responses["apps"] = {"apps_loop": [{"cmd": a} for a in self.apps]}
        if self.error:
            self.calls.append((params[0], list(params[1])))
            raise self.error
        return super().__call__(params)


@pytest.fixture
def server():
    return Booting()


@pytest.fixture
def client(server):
    return LMSClient(base_url="http://lms.local:9000", player_id="aa:bb",
                     transport=server)


# -- the list ------------------------------------------------------------------

@pytest.mark.parametrize("names, preferred, default", [
    ((), "tidal", ""),
    (("tidal", "qobuz"), "qobuz", "qobuz"),
    (("qobuz",), "tidal", "qobuz"),
])
def test_the_default_is_one_of_the_services_on_offer(names, preferred, default):
    assert Offered(names, preferred).default == default


def test_the_service_that_was_asked_for_becomes_the_default_when_it_arrives():
    offered = Offered(("qobuz",), "tidal")
    assert offered.add(["qobuz", "tidal"]) == ["tidal"]
    assert offered.default == "tidal"


# -- one round -----------------------------------------------------------------

def test_a_plugin_that_registers_late_is_offered(client, server, capsys):
    offered = Offered((), "tidal")
    assert ask_again(client, offered, ASK_AGAIN) == ASK_AGAIN * 2
    assert offered.names == ()
    server.apps = ("tidal", "qobuz")
    ask_again(client, offered, ASK_AGAIN)
    assert offered.names == ("tidal", "qobuz")
    assert "tidal, qobuz" in capsys.readouterr().out
    ask_again(client, offered, ASK_AGAIN)
    assert capsys.readouterr().out == ""      # said once


def test_a_service_missing_from_one_answer_is_not_taken_away(client, server):
    # The server restarting is the ordinary way for that to happen.
    offered = Offered(("tidal",), "tidal")
    ask_again(client, offered, ASK_AGAIN)
    assert offered.names == ("tidal",)


def test_it_asks_less_and_less_but_is_there_when_the_server_returns(client, server):
    offered, wait = Offered(), ASK_AGAIN
    for _ in range(10):
        wait = ask_again(client, offered, wait)
    assert wait == ASK_AT_MOST
    server.error = LMSUnreachable("off", delivered=False)
    assert ask_again(client, offered, wait) == ASK_AGAIN
    # A refusal is an answer: asking faster would get the same one.
    server.error = LMSRefused("no")
    assert ask_again(client, offered, 60) == 120


def test_its_failures_are_not_held_against_the_next_command(client, server):
    server.error = LMSUnreachable("off", delivered=False)
    for _ in range(BREAKER_THRESHOLD * 2):
        ask_again(client, Offered(), ASK_AGAIN)
    server.error = None
    client.pause()                      # dialled, not refused by the breaker
    assert server.last_call()[1] == ["pause", "1"]


def test_an_open_breaker_is_respected(client, server):
    server.error = LMSUnreachable("off", delivered=False)
    for _ in range(BREAKER_THRESHOLD):
        with pytest.raises(LMSUnreachable):
            client.pause()
    dialled = len(server.calls)
    assert ask_again(client, Offered(), 60) == ASK_AGAIN
    assert len(server.calls) == dialled


# -- the thread, and who reads the list ------------------------------------------

def test_the_watch_asks_until_it_is_stopped(client, server, monkeypatch):
    monkeypatch.setattr(services, "ASK_AGAIN", 0.001)
    server.apps = ("qobuz",)
    stop, offered = threading.Event(), Offered()
    thread = watch(client, offered, stop)
    for _ in range(500):
        if offered.names:
            break
        stop.wait(0.01)
    stop.set()
    thread.join(5)
    assert offered.names == ("qobuz",) and not thread.is_alive()


def test_a_conversation_already_open_uses_the_service_that_arrived(
        live_server, client, server, make_feed):
    offered = Offered((), "tidal")
    srv = live_server(client, services=offered, default_service="")
    say = {"text": "metti Time", "source": "tidal", "client": "phone"}
    srv.json_post("/api/v1/command", dict(say, text="pausa"))
    assert "services: []" in srv.get("/").text
    server.responses["tidal"] = make_feed(
        categories={"Songs": "S"},
        items={"S": [{"isaudio": 1, "url": "tidal://42.flc", "name": "Time"}]})
    offered.add(["tidal"])
    assert srv.json_post("/api/v1/command", say)["speech"] == "Riproduco Time da TIDAL."
    page = srv.get("/").text
    assert 'services: ["tidal"]' in page and "TIDAL" in page


def test_a_list_typed_by_hand_is_never_added_to():
    """Source scan, like the others about ``main()``: reaching this wiring for
    real would need a live music server."""
    import os

    from conftest import LOCALVOICE_DIR
    with open(os.path.join(LOCALVOICE_DIR, "server.py"), encoding="utf-8") as f:
        source = f.read()
    before = source[:source.index("watch(client, offered)")]
    assert before.rstrip().splitlines()[-2].strip().startswith("if auto and ")
