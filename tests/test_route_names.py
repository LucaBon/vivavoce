"""What reaches the app and what reaches the music server.

A route is its exact name, with or without a query string: everything else
belongs to the reverse proxy, which Material Skin depends on.
"""

import pytest
from conftest import ELSEWHERE_MATERIAL_URL, FakeUpstream

APP_PAGES = ("/", "/index.html", "/sw.js", "/manifest.webmanifest", "/tls",
             "/setup", "/license", "/ca.pem", "/nowplaying", "/players",
             "/artwork", "/asr", "/kidsafe", "/wakeword", "/wakeword/phrase")


@pytest.mark.parametrize("query", ["", "?", "?utm_source=x", "?a=/material/"])
@pytest.mark.parametrize("path", APP_PAGES)
def test_an_app_route_never_goes_to_the_music_server(live_server, path, query):
    upstream = FakeUpstream()
    live_server(proxy_open=upstream).try_get(path + query)
    assert upstream.requests == []


def test_the_page_opens_with_a_query_string(live_server):
    srv = live_server(proxy_open=FakeUpstream())
    assert srv.get("/?source=pwa").body == srv.get("/").body


@pytest.mark.parametrize("path", ["/license", "/kidsafe", "/player"])
def test_a_post_with_a_query_string_stays_here_too(live_server, path):
    upstream = FakeUpstream()
    srv = live_server(proxy_open=upstream)
    assert srv.try_post_json(path + "?x=1", {}).status == 200
    assert upstream.requests == []


@pytest.mark.parametrize("path", [
    "/material/?player=aa", "/material", "/cometd", "/jsonrpc.js",
    "/imageproxy/x.png?w=1", "/music/1/cover.jpg", "/plugins/x?y",
    "/settings/index.html?player=", "/status.html?p0=pause",
    # Ours by prefix only: these are not routes of this app.
    "/playersettings.html", "/artworkcache/1", "/asrx"])
def test_what_the_app_does_not_own_still_reaches_the_music_server(
        live_server, path):
    upstream = FakeUpstream()
    live_server(proxy_open=upstream).get(path)
    assert [r.selector for r in upstream.requests] == [path]


def test_a_near_spelling_does_not_get_round_the_json_check(live_server):
    # The cross-site guard looks the path up exactly, so a route matched by
    # prefix answered "/wakeword/phrase/" with none of its checks.
    class Store:
        phrase = "vivavoce"

        def set(self, phrase):
            self.phrase = phrase
    store = Store()
    srv = live_server(wake_phrase_store=store,
                      material_url=ELSEWHERE_MATERIAL_URL)
    assert srv.try_post("/wakeword/phrase/", b'{"phrase":"altro"}',
                        content_type="text/plain").status == 404
    assert store.phrase == "vivavoce"
