"""Tests for the voice-action business logic (actions.py), end-to-end through the
LMS client with a fake transport that simulates the real TIDAL 3-level navigation.
Covers happy paths, empty results, missing slots, and server errors (which must
degrade to a friendly Italian message)."""

import pytest

import actions
import playback
from messages import msg, set_lang
from actions import parse_song_query


# -- parse_song_query -----------------------------------------------------
# The language is spelled out per row because the connectors are per language:
# «by» and «from album» are English's and match nothing under Italian. See
# engine/connectors/ and tests/test_connectors.py.
@pytest.mark.parametrize(
    "lang, text, title, artist, album",
    [
        ("it", "Comfortably Numb", "Comfortably Numb", None, None),
        ("it", "Comfortably Numb Pink Floyd", "Comfortably Numb Pink Floyd", None, None),
        ("it", "Comfortably Numb dei Pink Floyd", "Comfortably Numb", "Pink Floyd", None),
        ("it", "Time di Hans Zimmer", "Time", "Hans Zimmer", None),
        ("en", "Yesterday by The Beatles", "Yesterday", "The Beatles", None),
        ("it", "Time dall'album Dark Side of the Moon", "Time", None, "Dark Side of the Moon"),
        ("it", "Time dall album The Wall", "Time", None, "The Wall"),
        ("en", "Money from album Dark Side", "Money", None, "Dark Side"),
        ("it", "la canzone Love", "Love", None, None),
        ("it", "", None, None, None),
    ],
)
def test_parse_song_query(lang, text, title, artist, album):
    assert parse_song_query(text, lang=lang) == {
        "title": title, "artist": artist, "album": album}


# -- play_song ------------------------------------------------------------
def test_play_song_plays_first_track(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Songs": "S"},
        items={"S": [{"isaudio": 1, "url": "tidal://42.flc", "name": "Time"}]},
    )
    msg = actions.play_song(lms, "time")
    assert msg == "Riproduco Time."
    assert ["playlist", "play", "tidal://42.flc"] in transport.commands()


def test_play_song_no_results(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(categories={"Songs": "S"}, items={"S": []})
    assert actions.play_song(lms, "brano inesistente") == (
        "Non ho trovato nessun brano per brano inesistente."
    )
    assert not any(c[:2] == ["playlist", "play"] for c in transport.commands())


@pytest.mark.parametrize("query", ["", "   ", None])
def test_play_song_missing_query(lms, transport, query):
    assert actions.play_song(lms, query) == "Non ho capito il titolo. Puoi ripetere?"
    assert transport.calls == []  # never touched the server


def test_play_song_server_error_is_friendly(lms, transport):
    transport.raise_on.add("tidal")
    assert actions.play_song(lms, "time") == msg("err_unreachable")


def test_play_song_falls_back_to_query_when_title_missing(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Songs": "S"}, items={"S": [{"isaudio": 1, "url": "tidal://7.flc"}]}
    )
    assert actions.play_song(lms, "misterioso") == "Riproduco misterioso."


# -- play_song "titolo dall'album X" (compound) ---------------------------
def _albums(album_tracks):
    return {
        "AL": [{"type": "playlist", "id": "ALB", "name": "The Wall"}],
        "ALB": album_tracks,
    }


def test_play_song_from_album(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Albums": "AL"},
        items=_albums(
            [
                {"isaudio": 1, "url": "tidal://1.flc", "name": "Mother"},
                {"isaudio": 1, "url": "tidal://2.flc", "name": "Comfortably Numb"},
            ]
        ),
    )
    msg = actions.play_song(lms, "Comfortably Numb dall'album The Wall")
    assert msg == "Riproduco Comfortably Numb dall'album The Wall."
    assert ["playlist", "play", "tidal://2.flc"] in transport.commands()


def test_play_song_from_album_title_missing_plays_whole_album(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Albums": "AL"},
        items=_albums([{"isaudio": 1, "url": "tidal://1.flc", "name": "Mother"}]),
    )
    msg = actions.play_song(lms, "Inesistente dall'album The Wall")
    assert "riproduco l'album" in msg.lower()
    assert ["tidal", "playlist", "play", "item_id:ALB"] in transport.commands()


def test_play_song_album_not_found(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(categories={"Songs": "S"}, items={})
    assert actions.play_song(lms, "X dall'album Y") == "Non ho trovato l'album Y."


# -- a stream that never arrives ------------------------------------------
# The incident these cover (2026-09-14, real hi-fi): the TIDAL plugin's token
# had expired. Its menu, its search and its urls were all perfectly healthy —
# «bla bla bla» came back as Gigi D'Agostino's, scored 1.00 — and the audio
# answered 401. LMS took the track, the player went back to stop, and the app
# said «Riproduco Bla Bla Bla» to a silent room. ``can_search`` cannot see
# this: it asks the half of the plugin that still works.
def _one_song(make_tidal, url="tidal://63261261.flc", name="Bla Bla Bla"):
    return make_tidal(categories={"Songs": "S"},
                      items={"S": [{"isaudio": 1, "url": url, "name": name}]})


def _stopped(title="Bla Bla Bla"):
    """What LMS answers when ONE track was queued and never started: with
    nowhere to walk to, the player is simply at stop."""
    return {"mode": "stop", "playlist_loop": [{"title": title}]}


def _walking(index=3, title="Bla Bla Bla"):
    """What it answers while a whole queue fails track by track — verbatim in
    shape from the real hi-fi, where twenty tracks reached index 19 with the
    elapsed time still at zero and the mode still «play»."""
    return {"mode": "play", "time": 0, "playlist_cur_index": str(index),
            "playlist_loop": [{"title": title}]}


def test_a_track_that_never_starts_names_the_service_instead_of_confirming(
        lms, transport, make_tidal):
    transport.responses["tidal"] = _one_song(make_tidal)
    transport.responses["status"] = _stopped()
    res = actions.play_song(lms, "bla bla bla")
    assert str(res) == "TIDAL non è collegato."
    assert res.ok is False
    assert res.kind == playback.STREAM_OFFLINE


def test_the_queue_that_will_never_play_is_emptied(lms, transport, make_tidal):
    transport.responses["tidal"] = _one_song(make_tidal)
    transport.responses["status"] = _stopped()
    actions.play_song(lms, "bla bla bla")
    # Nothing else put it there and nothing else will take it away: leaving it
    # would show a track in the now-playing panel that cannot be played.
    assert ["playlist", "clear"] in transport.commands()


def test_a_stream_still_filling_its_buffer_is_not_called_offline(
        lms, transport, make_tidal):
    # Measured against the real hi-fi: a healthy qobuz:// stream stays
    # mode=play with elapsed at ZERO for about three seconds while it buffers.
    # Reading the elapsed time instead of the mode would call every one of
    # those a dead service.
    transport.responses["tidal"] = _one_song(make_tidal, "tidal://42.flc", "Time")
    transport.responses["status"] = {"mode": "play", "time": 0,
                                     "playlist_loop": [{"title": "Time"}]}
    assert str(actions.play_song(lms, "time")) == "Riproduco Time."


def test_a_player_that_stops_answering_is_not_a_disconnected_service(
        lms, transport, make_tidal):
    # Two different facts, and the one that must not be invented is "TIDAL is
    # not connected" when what actually happened is that the hi-fi went away.
    transport.responses["tidal"] = _one_song(make_tidal, "tidal://42.flc", "Time")
    transport.raise_on.add("status")
    assert str(actions.play_song(lms, "time")) == "Riproduco Time."


def test_the_player_is_asked_only_after_the_settle(
        lms, transport, make_tidal, monkeypatch):
    # The wait is the whole mechanism: asked immediately, a dead stream still
    # reads mode=play (0.07s in the measurement) and nothing is caught.
    monkeypatch.setattr(playback, "PLAYBACK_SETTLE", 0.6)
    waited = []
    monkeypatch.setattr(playback.time, "sleep", waited.append)
    transport.responses["tidal"] = _one_song(make_tidal)
    transport.responses["status"] = _stopped()
    actions.play_song(lms, "bla bla bla")
    assert waited == [0.6]
    cmds = transport.commands()
    assert cmds.index(["playlist", "play", "tidal://63261261.flc"]) < \
        min(i for i, c in enumerate(cmds) if c[0] == "status")


def test_a_backend_that_cannot_name_its_service_is_not_made_to_wait(monkeypatch):
    # The sentence is «<service> is not connected»; with no name to put in it
    # there is nothing to report, so the check stands down instead of guessing
    # — and does not spend the settle on an answer it could not use.
    monkeypatch.setattr(playback, "PLAYBACK_SETTLE", 0.6)
    monkeypatch.setattr(playback.time, "sleep",
                        lambda _s: pytest.fail("waited for nothing"))

    class Nameless:
        def now_playing_info(self):
            pytest.fail("asked a player it had nothing to ask about")

    assert playback.after_play(Nameless()) == (None, playback.UNREAD)


def test_queueing_a_track_is_not_held_to_the_playback_check(
        lms, transport, make_tidal):
    # «aggiungi X alla coda» starts nothing, so a stopped player is the normal
    # state and says nothing about the service.
    transport.responses["tidal"] = _one_song(make_tidal, "tidal://42.flc", "Time")
    transport.responses["status"] = {"mode": "stop", "playlist_loop": []}
    res = actions.play_song(lms, "time", mode="add")
    assert res.ok is True
    assert ["playlist", "add", "tidal://42.flc"] in transport.commands()


def test_an_artists_whole_shelf_that_never_starts_names_the_service(
        lms, transport, make_tidal):
    # «canzoni di Gigi D'Agostino»: venti brani accettati, coda piena, stanza
    # muta. The same expired token as the song path, one branch over — and the
    # branch that queues twenty tracks is the one where the silence is worst.
    transport.responses["tidal"] = make_tidal(categories={"Artists": "A"},
                                              items=_artist_tracks())
    # Not a stopped player: at this point it is still «play», three tracks
    # into a queue it will fail all the way down. Reading the mode alone —
    # enough for one song — sees nothing here.
    transport.responses["status"] = _walking()
    res = actions.play_artist(lms, "Pink Floyd")
    assert str(res) == "TIDAL non è collegato."
    assert res.kind == playback.STREAM_OFFLINE
    assert ["playlist", "clear"] in transport.commands()


def test_one_unplayable_track_is_not_the_whole_service_being_out(
        lms, transport, make_tidal):
    # A top track whose rights lapsed in one country advances the queue by one
    # and then plays. Calling that «TIDAL non è collegato» would be a worse
    # lie than the one being fixed, so one is not enough: see WALKED_AWAY.
    transport.responses["tidal"] = make_tidal(categories={"Artists": "A"},
                                              items=_artist_tracks())
    transport.responses["status"] = _walking(index=1)
    res = actions.play_artist(lms, "Pink Floyd")
    assert res.ok is True
    assert "non è collegato" not in str(res)


def test_a_queue_that_is_merely_buffering_is_not_walking(lms, transport, make_tidal):
    # Still on the track it started, nothing played yet: three seconds of this
    # is what a healthy stream looks like.
    transport.responses["tidal"] = make_tidal(categories={"Artists": "A"},
                                              items=_artist_tracks())
    transport.responses["status"] = _walking(index=0)
    assert actions.play_artist(lms, "Pink Floyd").ok is True


def test_an_album_that_never_starts_names_the_service(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Albums": "AL"},
        items={"AL": [{"type": "playlist", "id": "ALB", "name": "The Wall"}]},
    )
    transport.responses["status"] = _stopped("The Wall")
    assert str(actions.play_album(lms, "the wall")) == "TIDAL non è collegato."


def test_a_playlist_that_never_starts_names_the_service(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Playlists": "PL"},
        items={"PL": [{"type": "playlist", "id": "P1", "name": "Relax"}]},
    )
    transport.responses["status"] = _stopped("Relax")
    assert str(actions.play_playlist(lms, "relax")) == "TIDAL non è collegato."


def test_the_local_library_is_not_held_to_the_streaming_check(
        lms, transport, make_tidal):
    # A client is always aimed at SOME service, so a local row that does not
    # play must never come back as «TIDAL non è collegato»: that would blame a
    # service nobody asked anything of. The library has its own answer for
    # audio a plugin owns — blocking_service, which reads the row's own url.
    transport.responses["titles"] = {"titles_loop": [
        {"id": 7, "title": "Time", "artist": "Pink Floyd",
         "url": "file:///srv/mediaserver/time.flac"}]}
    transport.responses["status"] = _stopped("Time")
    res = actions.play_local(lms, "Time")
    assert res.ok is True
    assert "non è collegato" not in str(res)


# -- play_album -----------------------------------------------------------
def test_play_album(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Albums": "AL"},
        items={"AL": [{"type": "playlist", "id": "ALB", "name": "The Wall"}]},
    )
    assert actions.play_album(lms, "the wall") == "Riproduco l'album The Wall."
    assert ["tidal", "playlist", "play", "item_id:ALB"] in transport.commands()


def test_play_album_not_found(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(categories={"Songs": "S"}, items={})
    assert actions.play_album(lms, "x") == "Non ho trovato l'album x."


# -- conversational: list -> choose ---------------------------------------
def _artist_tracks():
    return {
        "A": [{"type": "outline", "id": "AR", "name": "Pink Floyd"}],
        "AR": [{"name": "Top Tracks", "id": "TT"}],
        "TT": [
            {"isaudio": 1, "url": "tidal://1.flc", "name": "Time"},
            {"isaudio": 1, "url": "tidal://2.flc", "name": "Money"},
        ],
    }


def test_top_tracks_list(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Artists": "A"}, items=_artist_tracks()
    )
    res = actions.top_tracks_list(lms, "pink floyd")
    assert res["candidates"] == [
        {"title": "Time", "url": "tidal://1.flc",
         "listed_under": "Pink Floyd"},
        {"title": "Money", "url": "tidal://2.flc",
         "listed_under": "Pink Floyd"},
    ]
    assert "1: Time" in res["speech"] and "2: Money" in res["speech"]


def test_top_tracks_list_missing_artist(lms, transport):
    assert actions.top_tracks_list(lms, None)["candidates"] == []
    assert transport.calls == []


def test_choose_from_plays_selected(lms, transport):
    candidates = [
        {"title": "Time", "url": "tidal://1.flc"},
        {"title": "Money", "url": "tidal://2.flc"},
    ]
    assert actions.choose_from(lms, candidates, 2) == "Riproduco Money."
    assert ["playlist", "play", "tidal://2.flc"] in transport.commands()


def test_choose_from_out_of_range(lms, transport):
    candidates = [{"title": "Time", "url": "tidal://1.flc"}]
    assert actions.choose_from(lms, candidates, 5) == "Scegli un numero da 1 a 1."
    assert transport.calls == []


def test_choose_from_no_previous_list(lms, transport):
    assert "Prima chiedimi un elenco" in actions.choose_from(lms, None, 1)
    assert transport.calls == []


# -- choose_by_name (pick a listed candidate by its title) ----------------
_LOCAL_ALBUM_CANDS = [
    {"title": "90125", "action": "play_album_id", "arg": 345},
    {"title": "Fragile", "action": "play_album_id", "arg": 9},
]


def test_choose_by_name_plays_selected(lms, transport):
    assert actions.choose_by_name(lms, _LOCAL_ALBUM_CANDS, "Fragile") == "Riproduco Fragile."
    assert ["playlistcontrol", "cmd:load", "album_id:9"] in transport.commands()


def test_choose_by_name_extra_words(lms, transport):
    assert actions.choose_by_name(
        lms, _LOCAL_ALBUM_CANDS, "l'album Fragile") == "Riproduco Fragile."
    assert ["playlistcontrol", "cmd:load", "album_id:9"] in transport.commands()


def test_choose_by_name_accent_insensitive(lms, transport):
    candidates = [{"title": "Café Blue", "action": "play_album_id", "arg": 7}]
    assert actions.choose_by_name(lms, candidates, "cafe blue") == "Riproduco Café Blue."
    assert ["playlistcontrol", "cmd:load", "album_id:7"] in transport.commands()


def test_choose_by_name_tidal_url_candidate(lms, transport):
    candidates = [{"title": "Time", "url": "tidal://1.flc"}]
    assert actions.choose_by_name(lms, candidates, "Time") == "Riproduco Time."
    assert ["playlist", "play", "tidal://1.flc"] in transport.commands()


def test_choose_by_name_no_match_returns_none(lms, transport):
    assert actions.choose_by_name(lms, _LOCAL_ALBUM_CANDS, "Dark Side") is None
    assert transport.calls == []


# -- an open list must not eat the next request -----------------------------
# A list stays pickable for five minutes, and step 2 of choose_by_name accepts
# a title that merely OCCURS inside what was said. So «quali brani dei Pink
# Floyd» followed by «metti Money for Nothing dei Dire Straits» played the
# «Money» that was on the list: something started, it was the wrong thing, and
# nothing in the reply said so. What decides now is what is LEFT once the
# title is lifted out — filler and articles, or content.
_OPEN_LIST = [{"title": "Time", "url": "tidal://1.flc"},
              {"title": "Money", "url": "tidal://2.flc"}]


@pytest.mark.parametrize("phrase", [
    "Money for Nothing dei Dire Straits",
    "Money for Nothing",
    "Time After Time",
    "Money Money Money degli ABBA",
    "Time of Your Life",
])
def test_a_listed_title_inside_a_longer_request_is_not_a_pick(
        lms, transport, phrase):
    assert actions.choose_by_name(lms, _OPEN_LIST, phrase) is None
    assert transport.calls == []


@pytest.mark.parametrize("phrase", [
    "Money", "la canzone Money", "il brano Money", "Money per favore",
    "Time", "l'album Time",
])
def test_filler_around_a_listed_title_is_still_a_pick(lms, transport, phrase):
    assert actions.choose_by_name(lms, _OPEN_LIST, phrase) is not None
    assert transport.commands()


def test_the_filler_is_the_language_of_the_turn(lms, transport):
    # English's articles are not Italian's, and the table each request reads
    # is the one for the language it was said in (engine/connectors/).
    set_lang("en")
    try:
        assert actions.choose_by_name(lms, _OPEN_LIST, "the song Money") is not None
        assert actions.choose_by_name(
            lms, _OPEN_LIST, "Money for Nothing by Dire Straits") is None
    finally:
        set_lang("it")


def test_choose_by_name_empty_candidates(lms, transport):
    assert actions.choose_by_name(lms, None, "Fragile") is None
    assert actions.choose_by_name(lms, [], "Fragile") is None
    assert transport.calls == []


def test_choose_by_name_empty_name(lms, transport):
    assert actions.choose_by_name(lms, _LOCAL_ALBUM_CANDS, "   ") is None
    assert transport.calls == []


def test_choose_by_name_blocked_candidate(lms, transport):
    candidates = [{"title": "Brano Cattivo", "url": "tidal://1.flc"}]
    guard = actions.Guard(restricted=True, blocklist=["brano cattivo"])
    assert actions.choose_by_name(lms, candidates, "Brano Cattivo",
                                  guard=guard) == actions.BLOCKED_SPEECH
    assert transport.calls == []


def test_choose_by_name_unreachable(lms, transport):
    transport.raise_on.add("playlistcontrol")
    assert actions.choose_by_name(lms, _LOCAL_ALBUM_CANDS, "Fragile") == msg("err_unreachable")


# -- play_artist ----------------------------------------------------------
def test_play_artist_happy(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Artists": "A"},
        items={
            "A": [{"type": "outline", "id": "AR", "name": "Pink Floyd"}],
            "AR": [{"name": "Top Tracks", "id": "TT"}],
            "TT": [
                {"isaudio": 1, "url": "tidal://1.flc", "name": "A"},
                {"isaudio": 1, "url": "tidal://2.flc", "name": "B"},
            ],
        },
    )
    assert actions.play_artist(lms, "pink floyd") == "Riproduco la musica di Pink Floyd."
    cmds = transport.commands()
    assert ["playlist", "play", "tidal://1.flc"] in cmds
    assert ["playlist", "add", "tidal://2.flc"] in cmds


def test_play_artist_not_found(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(categories={"Songs": "S"}, items={})
    assert actions.play_artist(lms, "sconosciuto") == "Non ho trovato l'artista sconosciuto."


def test_play_artist_found_but_not_playable(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Artists": "A"},
        items={
            "A": [{"type": "outline", "id": "AR", "name": "X"}],
            "AR": [{"name": "Biography", "id": "BIO"}],  # no playable child
        },
    )
    assert actions.play_artist(lms, "x") == "Non riesco a riprodurre l'artista x."


def test_play_artist_missing_slot(lms, transport):
    assert actions.play_artist(lms, None) == "Non ho capito l'artista. Puoi ripetere?"
    assert transport.calls == []


# -- play_playlist --------------------------------------------------------
def test_play_playlist_happy(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Playlists": "P"},
        items={"P": [{"type": "playlist", "id": "P0", "name": "Jazz Vibes"}]},
    )
    assert actions.play_playlist(lms, "jazz") == "Riproduco la playlist jazz."
    assert ["tidal", "playlist", "play", "item_id:P0"] in transport.commands()


def test_play_playlist_not_found(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(categories={"Songs": "S"}, items={})
    assert actions.play_playlist(lms, "assente") == "Non ho trovato la playlist assente."


# -- local library --------------------------------------------------------
def test_play_local_album(lms, transport):
    transport.responses["albums"] = {
        "albums_loop": [{"id": 345, "album": "90125", "artist": "Yes"}]
    }
    assert actions.play_local(lms, "90125") == "Riproduco l'album 90125 dalla tua musica."
    assert ["playlistcontrol", "cmd:load", "album_id:345"] in transport.commands()


def test_play_local_artist(lms, transport):
    transport.responses["albums"] = {"count": 0}
    transport.responses["artists"] = {"artists_loop": [{"id": 1158, "artist": "Aerosmith"}]}
    assert actions.play_local(lms, "aerosmith") == "Riproduco Aerosmith dalla tua musica."
    assert ["playlistcontrol", "cmd:load", "artist_id:1158"] in transport.commands()


def test_play_local_track(lms, transport):
    transport.responses["albums"] = {"count": 0}
    transport.responses["artists"] = {"count": 0}
    transport.responses["titles"] = {
        "titles_loop": [{"id": 3439, "title": "Owner Of A Lonely Heart"}]
    }
    assert actions.play_local(lms, "owner of a lonely heart") == (
        "Riproduco Owner Of A Lonely Heart dalla tua musica."
    )
    assert ["playlistcontrol", "cmd:load", "track_id:3439"] in transport.commands()


def test_play_local_not_found(lms, transport):
    for name in ("albums", "artists", "titles"):
        transport.responses[name] = {"count": 0}
    assert actions.play_local(lms, "boh") == "Non ho trovato boh nella tua musica."


def test_play_local_missing_query(lms, transport):
    assert actions.play_local(lms, "   ") == "Non ho capito cosa mettere. Puoi ripetere?"
    assert transport.calls == []


def test_local_albums_list_and_choose(lms, transport):
    transport.responses["artists"] = {"artists_loop": [{"id": 1, "artist": "Yes"}]}
    transport.responses["albums"] = {
        "albums_loop": [{"id": 345, "album": "90125"}, {"id": 9, "album": "Fragile"}]
    }
    res = actions.local_albums_list(lms, "yes")
    assert res["candidates"] == [
        {"title": "90125", "action": "play_album_id", "arg": 345,
         "listed_under": "Yes"},
        {"title": "Fragile", "action": "play_album_id", "arg": 9,
         "listed_under": "Yes"},
    ]
    assert "1: 90125" in res["speech"]
    # choosing #2 plays that album by id (generalised choose_from dispatch)
    assert actions.choose_from(lms, res["candidates"], 2) == "Riproduco Fragile."
    assert ["playlistcontrol", "cmd:load", "album_id:9"] in transport.commands()


def test_local_albums_list_unknown_artist(lms, transport):
    transport.responses["artists"] = {"count": 0}
    assert actions.local_albums_list(lms, "x")["candidates"] == []


# -- transport controls ---------------------------------------------------
def test_pause_resume_next_previous(lms, transport):
    assert actions.pause(lms) == "In pausa."
    assert actions.resume(lms) == "Riprendo la riproduzione."
    assert actions.next_track(lms) == "Brano successivo."
    assert actions.previous_track(lms) == "Brano precedente."
    assert transport.commands() == [
        ["pause", "1"],
        ["pause", "0"],
        ["playlist", "index", "+1"],
        ["playlist", "index", "-1"],
    ]


def test_pause_server_error(lms, transport):
    transport.raise_on.add("pause")
    assert actions.pause(lms) == msg("err_unreachable")


# -- volume ---------------------------------------------------------------
def test_volume_up(lms, transport):
    assert actions.change_volume(lms, "up") == "Volume alzato."
    assert transport.last_call()[1] == ["mixer", "volume", "+5"]


def test_volume_down(lms, transport):
    assert actions.change_volume(lms, "down") == "Volume abbassato."
    assert transport.last_call()[1] == ["mixer", "volume", "-5"]


def test_volume_invalid_direction_raises(lms):
    with pytest.raises(ValueError):
        actions.change_volume(lms, "sideways")


# -- now playing ----------------------------------------------------------
def test_now_playing_with_artist(lms, transport):
    transport.responses["status"] = {
        "playlist_loop": [{"title": "Time", "artist": "Pink Floyd"}]
    }
    assert actions.now_playing(lms) == "Sta suonando Time di Pink Floyd."


def test_now_playing_without_artist(lms, transport):
    transport.responses["status"] = {"playlist_loop": [{"title": "Radio 1"}]}
    assert actions.now_playing(lms) == "Sta suonando Radio 1."


def test_now_playing_nothing(lms, transport):
    transport.responses["status"] = {"mode": "stop"}
    assert actions.now_playing(lms) == "Al momento non sta suonando niente."


def test_now_playing_server_error(lms, transport):
    transport.raise_on.add("status")
    assert actions.now_playing(lms) == msg("err_unreachable")


# -- kid-safe blocklist: matching primitives ------------------------------
def test_normalize_strips_accents_and_case():
    assert actions._normalize("Andrà TUTTO") == "andra tutto"


def test_parse_blocklist_splits_dedupes_keeps_display_form():
    assert actions.parse_blocklist("Song X, Some Singer\nsong x, ") == [
        "Song X",
        "Some Singer",
    ]


@pytest.mark.parametrize("raw", ["", None, "  ,  \n "])
def test_parse_blocklist_empty(raw):
    assert actions.parse_blocklist(raw) == []


def test_is_blocked_word_boundary_no_false_positive():
    # a blocked "ass" must NOT match inside "bass"
    assert actions.is_blocked("bassista", ["ass"]) is False
    assert actions.is_blocked("che ass pazzesco", ["ass"]) is True


def test_is_blocked_accent_insensitive_multiword():
    assert actions.is_blocked("La Canzone Proibita", ["canzone proibita"]) is True
    assert actions.is_blocked("perche", ["perché"]) is True


# -- an apostrophe next to a blocked term -------------------------------------
#
# _normalize DELETES apostrophes, which is what lets the recogniser's «dont stop
# me now» reach "Don't Stop Me Now" — and it welded the blocked term to its
# neighbour, so \bterm\b stopped matching and the blocklist silently let the
# request through. Elision makes that the common case in Italian, not the exotic
# one: every L'/dell'/un'/sull' in a title is a place a blocked name can hide.

@pytest.mark.parametrize("text, term", [
    ("metti L'Estasi dell'Oro", "Estasi"),          # elision, term after L'
    ("metti L'Estasi dell'Oro", "Oro"),             # elision, term after dell'
    ("metti l'album Eminem's Greatest Hits", "Eminem"),   # English possessive
    ("metti un'Altra Storia", "Altra"),             # elision after un'
    ("metti Sull'Onda", "Onda"),                    # elision after sull'
    ("metti L’Estasi dell’Oro", "Estasi"),          # curly apostrophe (U+2019)
])
def test_is_blocked_sees_through_an_apostrophe(text, term):
    assert actions.is_blocked(text, [term]) is True


def test_a_blocked_term_written_with_the_apostrophe_still_matches():
    # The term itself carries the apostrophe, the request does not (or vice
    # versa): both readings have to agree, or the blocklist depends on how the
    # owner happened to type it.
    assert actions.is_blocked("metti lestasi", ["L'Estasi"]) is True
    assert actions.is_blocked("metti L'Estasi", ["lestasi"]) is True


def test_the_dropped_apostrophe_still_blocks():
    # The reason deletion exists in the first place: Web Speech writes «dont».
    assert actions.is_blocked("metti dont stop me now", ["Don't Stop"]) is True
    assert actions.is_blocked("metti Don't Stop Me Now", ["dont stop"]) is True


def test_an_apostrophe_does_not_create_a_false_positive():
    # Splitting on the apostrophe must not hand a blocked single letter a word
    # of its own, nor break the boundary rule the 'bass'/'ass' test pins.
    assert actions.is_blocked("metti l'amore", ["more"]) is False
    assert actions.is_blocked("metti L'Estasi dell'Oro", ["Estate"]) is False
    assert actions.is_blocked("metti il bassista", ["ass"]) is False


def test_blocks_item_sees_through_an_apostrophe():
    g = _restricted(["Eminem"])
    assert g.blocks_item({"id": "a1", "title": "Eminem's Greatest Hits"}) is True
    # The hole this closes: TIDAL album rows carry {id, title} and no artist,
    # so the title is the only field that can catch the name at all.
    assert g.blocks_item({"id": "a2", "title": "L'Eminem Show"}) is True


def test_play_song_blocked_by_an_elided_resolved_title(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Songs": "S"},
        items={"S": [{"isaudio": 1, "url": "tidal://e.flc",
                      "name": "L'Estasi dell'Oro"}]},
    )
    msg = actions.play_song(lms, "qualcosa", guard=_restricted(["Estasi"]))
    assert msg == BLOCK
    assert not any(c[:2] == ["playlist", "play"] for c in transport.commands())


# -- Guard ----------------------------------------------------------------
def test_guard_transparent_when_not_restricted():
    g = actions.Guard(restricted=False, blocklist=["x"])
    assert g.blocks("x") is False


def test_guard_blocks_only_listed_terms_when_restricted():
    g = actions.Guard(restricted=True, blocklist=["cattivo"])
    assert g.blocks("brano cattivo") is True
    assert g.blocks("brano buono") is False


# -- guarded playback -----------------------------------------------------
BLOCK = actions.BLOCKED_SPEECH


def _restricted(blocklist):
    return actions.Guard(restricted=True, blocklist=blocklist)


def test_play_song_blocked_before_search(lms, transport):
    msg = actions.play_song(lms, "canzone vietata", guard=_restricted(["canzone vietata"]))
    assert msg == BLOCK
    assert transport.calls == []  # never even hit LMS


def test_play_song_blocked_by_resolved_title(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Songs": "S"},
        items={"S": [{"isaudio": 1, "url": "tidal://9.flc", "name": "Brutto Brano"}]},
    )
    msg = actions.play_song(lms, "qualcosa", guard=_restricted(["brutto brano"]))
    assert msg == BLOCK
    assert not any(c[:2] == ["playlist", "play"] for c in transport.commands())


def test_play_song_allowed_when_term_not_listed(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Songs": "S"},
        items={"S": [{"isaudio": 1, "url": "tidal://42.flc", "name": "Time"}]},
    )
    msg = actions.play_song(lms, "time", guard=_restricted(["altro"]))
    assert msg == "Riproduco Time."


def test_play_artist_blocked(lms, transport):
    msg = actions.play_artist(lms, "Cantante Vietato", guard=_restricted(["cantante vietato"]))
    assert msg == BLOCK
    assert transport.calls == []


def test_play_album_blocked(lms, transport):
    assert actions.play_album(lms, "Album X", guard=_restricted(["album x"])) == BLOCK


def test_play_playlist_blocked(lms, transport):
    assert actions.play_playlist(lms, "Lista X", guard=_restricted(["lista x"])) == BLOCK


def test_play_local_blocked(lms, transport):
    assert actions.play_local(lms, "Roba X", guard=_restricted(["roba x"])) == BLOCK
    assert transport.calls == []


def test_choose_from_blocked_candidate(lms, transport):
    candidates = [{"title": "Brano Cattivo", "url": "tidal://1.flc"}]
    assert actions.choose_from(lms, candidates, 1, guard=_restricted(["brano cattivo"])) == BLOCK
    assert transport.calls == []


def test_top_tracks_list_filters_blocked_candidates(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Artists": "A"}, items=_artist_tracks()
    )
    res = actions.top_tracks_list(lms, "pink floyd", guard=_restricted(["money"]))
    titles = [c["title"] for c in res["candidates"]]
    assert titles == ["Time"]  # "Money" dropped from the read-aloud list


# -- voice-editable blocklist (owner only) --------------------------------
class MemStore:
    """In-memory stand-in for BlocklistStore (get/put), no AWS."""

    def __init__(self, terms=None):
        self.terms = list(terms or [])

    def get(self):
        return list(self.terms)

    def put(self, terms):
        self.terms = list(terms)


def test_add_block_owner_persists():
    store = MemStore()
    assert actions.add_block(store, "Cattiva Canzone", is_owner=True) == (
        "Ok, ho bloccato Cattiva Canzone."
    )
    assert store.get() == ["Cattiva Canzone"]


def test_add_block_idempotent_accent_insensitive():
    store = MemStore(["Perché"])
    assert "già" in actions.add_block(store, "perche", is_owner=True)
    assert store.get() == ["Perché"]  # unchanged


def test_add_block_non_owner_refused_and_no_write():
    store = MemStore()
    assert actions.add_block(store, "X", is_owner=False) == actions.NOT_OWNER_SPEECH
    assert store.get() == []


def test_add_block_empty_term():
    store = MemStore()
    assert "Non ho capito" in actions.add_block(store, "  ", is_owner=True)
    assert store.get() == []


def test_remove_block_owner():
    store = MemStore(["Uno", "Due"])
    assert actions.remove_block(store, "uno", is_owner=True) == "Ok, ho sbloccato uno."
    assert store.get() == ["Due"]


def test_remove_block_not_present():
    store = MemStore(["Uno"])
    assert "non è nella lista" in actions.remove_block(store, "tre", is_owner=True)
    assert store.get() == ["Uno"]


def test_remove_block_non_owner_refused():
    store = MemStore(["Uno"])
    assert actions.remove_block(store, "uno", is_owner=False) == actions.NOT_OWNER_SPEECH
    assert store.get() == ["Uno"]


def test_list_blocks_owner():
    store = MemStore(["Uno", "Due"])
    assert actions.list_blocks(store, is_owner=True) == "Brani bloccati: Uno, Due."


def test_list_blocks_empty():
    assert actions.list_blocks(MemStore(), is_owner=True) == (
        "La lista dei brani bloccati è vuota."
    )


def test_list_blocks_non_owner_refused():
    assert actions.list_blocks(MemStore(["Uno"]), is_owner=False) == actions.NOT_OWNER_SPEECH


def test_add_block_reports_store_failure():
    class FailStore(MemStore):
        def put(self, terms):
            from blocklist_store import BlocklistStoreError

            raise BlocklistStoreError("boom")

    assert "Non riesco a salvare" in actions.add_block(FailStore(), "X", is_owner=True)


# -- play_local_artist ------------------------------------------------------
# The artist branch's local half. play_local is the generic resolver and reads
# back "intendevi?" whenever the winning category holds two distinct rows; a
# request that already named a category must not be answered from another one,
# nor asked about because of one.
def test_play_local_artist_plays_the_whole_discography(lms, transport):
    transport.responses["artists"] = {
        "artists_loop": [{"id": 42, "artist": "Pink Floyd"}]}
    assert actions.play_local_artist(lms, "Pink Floyd") == \
        "Riproduco Pink Floyd dalla tua musica."
    assert ["playlistcontrol", "cmd:load", "artist_id:42"] in transport.commands()


def test_play_local_artist_ignores_albums_and_tracks_of_the_same_name(
        lms, transport):
    transport.responses["artists"] = {
        "artists_loop": [{"id": 42, "artist": "Pink Floyd"}]}
    transport.responses["albums"] = {
        "albums_loop": [{"id": 7, "album": "Pink Floyd", "artist": "Pink Floyd"}]}
    transport.responses["titles"] = {"titles_loop": [
        {"id": 1, "title": "Pink Floyd Medley", "artist": "Various"},
        {"id": 2, "title": "Pink Floyd Live", "artist": "Various"},
    ]}
    assert actions.play_local_artist(lms, "Pink Floyd") == \
        "Riproduco Pink Floyd dalla tua musica."
    # Only the artists table was ever asked.
    assert [c[0] for c in transport.commands()] == ["artists", "playlistcontrol"]


def test_play_local_artist_asks_when_two_artists_are_close(lms, transport):
    transport.responses["artists"] = {"artists_loop": [
        {"id": 42, "artist": "Pink Floyd"},
        {"id": 43, "artist": "Pink Floyd Tribute Band"},
    ]}
    res = actions.play_local_artist(lms, "Pink Floyd")
    assert res.kind == "disambiguate" and res.ok
    assert [c["arg"] for c in res.candidates] == [42, 43]
    assert all(cmd[0] != "playlistcontrol" for cmd in transport.commands())


def test_play_local_artist_not_found(lms, transport):
    assert actions.play_local_artist(lms, "Pink Floyd") == \
        "Non ho Pink Floyd nella tua musica."
    assert all(cmd[0] != "playlistcontrol" for cmd in transport.commands())


def test_play_local_artist_missing_slot(lms, transport):
    assert actions.play_local_artist(lms, "   ") == \
        "Non ho capito l'artista. Puoi ripetere?"
    assert transport.calls == []


def test_play_local_artist_unreachable(lms, transport):
    transport.raise_on.add("artists")
    assert actions.play_local_artist(lms, "Pink Floyd") == \
        "Non riesco a contattare l'impianto in questo momento. Riprova tra poco."


def test_play_local_artist_blocked(lms, transport):
    assert actions.play_local_artist(
        lms, "Cantante Vietato", guard=_restricted(["cantante vietato"])) == BLOCK
    assert transport.calls == []
