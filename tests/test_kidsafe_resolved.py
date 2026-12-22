"""Kid-safe against what the service RESOLVED, not what was asked for.

With "Eminem" blocked, nothing in «metti l'album The Marshall Mathers LP» is a
blocked word, and neither is a mis-heard «eminen». TIDAL's album and artist
rows do not say whose they are either, so these used to play.
"""

import pytest

import actions
from guard import Guard
from playback import started
from router import Router

ALBUM = "The Marshall Mathers LP"


@pytest.fixture
def guard():
    return Guard(restricted=True, blocklist=["Eminem"])


@pytest.fixture
def eminem(transport, make_tidal):
    """A TIDAL whose rows name no artist; the player's status does."""
    transport.responses["tidal"] = make_tidal(
        categories={"Albums": "B", "Artists": "A"},
        items={"B": [{"id": "B.0", "name": ALBUM}],
               "B.0": [{"isaudio": 1, "url": "tidal://7.flc", "name": "Stan"}],
               "A": [{"id": "A.0", "name": "Eminem"}],
               "A.0": [{"id": "A.0.1", "name": "Top Tracks"}],
               "A.0.1": [{"isaudio": 1, "url": "tidal://8.flc",
                          "name": "Lose Yourself"}]})
    transport.responses["status"] = {
        "mode": "play", "playlist_loop": [{"title": "Stan", "artist": "Eminem"}]}
    return transport


@pytest.mark.parametrize("ask", [
    lambda lms, g: actions.play_album(lms, ALBUM, guard=g),
    lambda lms, g: actions.play_song(lms, f"Stan dall'album {ALBUM}", guard=g),
    lambda lms, g: actions.play_song(lms, f"Nope dall'album {ALBUM}", guard=g),
], ids=["album", "song-from-album", "missing-song-so-the-album"])
def test_a_blocked_artists_album_does_not_go_on_playing(lms, eminem, guard, ask):
    reply = ask(lms, guard)
    assert reply == actions.BLOCKED_SPEECH and reply.ok is False
    assert eminem.commands()[-1] == ["playlist", "clear"]


def test_the_album_still_plays_for_whoever_is_unlocked(lms, eminem):
    reply = actions.play_album(lms, ALBUM, guard=Guard(False, ["Eminem"]))
    assert reply.ok
    assert ["playlist", "clear"] not in eminem.commands()


def test_somebody_elses_album_still_plays(lms, eminem):
    reply = actions.play_album(lms, ALBUM, guard=Guard(True, ["Nobody"]))
    assert reply.ok
    assert ["playlist", "clear"] not in eminem.commands()


def test_a_backend_with_no_service_name_is_asked_too(guard):
    # after_play does not read the player there, so started() has to.
    class Player:
        cleared = False

        def now_playing_info(self):
            return {"title": "Stan", "artist": "Eminem", "mode": "play"}

        def clear_queue(self):
            self.cleared = True

    player = Player()
    reply = started(player, actions.ActionResult("ok", ok=True), guard)
    assert reply == actions.BLOCKED_SPEECH and player.cleared


def test_a_misheard_blocked_artist_gets_no_top_tracks(lms, eminem, guard):
    out = actions.top_tracks_list(lms, "eminen", guard=guard)
    assert out["speech"] == actions.BLOCKED_SPEECH
    assert out["candidates"] == []


def test_a_list_opened_while_unlocked_is_still_guarded_after(lms, eminem, guard):
    rows = actions.top_tracks_list(lms, "Eminem")["candidates"]
    assert rows
    assert actions.choose_from(lms, rows, 1, guard=guard) == actions.BLOCKED_SPEECH


def test_local_albums_check_the_artist_they_found(lms, transport, guard):
    transport.responses["artists"] = {"artists_loop": [
        {"id": 3, "artist": "Eminem"}]}
    transport.responses["albums"] = {"albums_loop": [{"id": 5, "album": ALBUM}]}
    rows = actions.local_albums_list(lms, "eminen")["candidates"]
    assert rows
    assert actions.choose_from(lms, rows, 1, guard=guard) == actions.BLOCKED_SPEECH
    out = actions.local_albums_list(lms, "eminen", guard=guard)
    assert out["speech"] == actions.BLOCKED_SPEECH and not out["candidates"]


@pytest.mark.parametrize("lang, add, remove", [
    ("it", "blocca Eminem per favore", "sblocca Eminem, grazie"),
    ("en", "block Eminem please", "unblock Eminem, please"),
    ("de", "sperre Eminem bitte", "entsperre Eminem, bitte"),
    ("fr", "bloque Eminem s'il te plaît", "débloque Eminem s'il te plaît"),
    ("es", "bloquea Eminem por favor", "desbloquea Eminem por favor"),
])
def test_politeness_is_not_part_of_a_blocked_name(lms, tmp_path, lang, add, remove):
    from conftest import FakeLicense
    from pro.kidsafe import KidSafe
    ks = KidSafe(str(tmp_path), FakeLicense(pro=True))
    ks.enable("123456", "parent")
    router = Router(lms, kidsafe=ks, client_id="parent")
    router.handle(add, lang=lang)
    assert ks.terms() == ["Eminem"]
    router.handle(remove, lang=lang)
    assert ks.terms() == []


def test_a_title_made_of_polite_words_can_be_blocked(lms, tmp_path):
    from conftest import FakeLicense
    from pro.kidsafe import KidSafe
    ks = KidSafe(str(tmp_path), FakeLicense(pro=True))
    ks.enable("123456", "parent")
    router = Router(lms, kidsafe=ks, client_id="parent")
    router.handle("block Dido Thank You", lang="en")
    router.handle("blocca Grazie Roma", lang="it")
    assert ks.terms() == ["Dido Thank You", "Grazie Roma"]
