"""Shuffle, repeat, mute, start over, favourites, help — and a volume that is
fixed — on both music systems.

One sentence per intent and language is in ``test_intent_table.py``. Here are
the other ways of saying it, the songs that must not be mistaken for it, and
the replies when the system cannot or will not. What a player with a fixed
output answers is SIMULATED: the field names were read in the servers' source,
not off such a player.
"""

import dataclasses

import pytest

import actions
from conftest import FakeLicense
from lang import PACKS
from messages import msg, set_lang
from player.composite import Composite
from player.errors import PlayerRefused
from player.protocols import EVERYTHING, Capabilities
from pro.kidsafe import KidSafe
from router import Router
from test_common_phrases import searched
from test_composite import ShelfWithTracks
from test_spoken_intents import THREE_FILES, Player, book_playing

LANGS = sorted(PACKS)
URL = "file:///money.flac"
MONEY = {"title": "Money", "artist": "Pink Floyd", "url": URL, "duration": 382}


def status(**extra):
    return {"mode": "play", "time": 100, "mixer volume": 100,
            "playlist_tracks": 1, "playlist_loop": [dict(MONEY)], **extra}


@pytest.fixture
def router(lms, transport, make_tidal):
    transport.responses["tidal"] = make_tidal(
        categories={"Songs": "S", "Albums": "AL", "Artists": "AR", "Playlists": "P"})
    transport.responses["status"] = status()
    transport.responses["favorites"] = {"exists": 0}
    return Router(lms)


def said(router, phrase, lang="it"):
    set_lang(lang)
    reply = router.handle(phrase, lang=lang)
    set_lang(lang)
    return reply


# -- other ways of saying it, and the songs beside them -----------------------------

SHUFFLE, ORDER = ["playlist", "shuffle", "1"], ["playlist", "shuffle", "0"]
ONE, ALL, NO_REPEAT = (["playlist", "repeat", n] for n in "120")
MUTE, UNMUTE = ["mixer", "muting", "1"], ["mixer", "muting", "0"]
RESTART = ["time", "0"]

COMMANDS = [
    ("it", "mischia le canzoni", SHUFFLE), ("it", "attiva lo shuffle", SHUFFLE),
    ("it", "metti la musica in ordine casuale", SHUFFLE),
    ("it", "non mischiare più", ORDER), ("it", "metti questa canzone in loop", ONE),
    ("it", "ripeti l'album", ALL), ("it", "non ripetere più", NO_REPEAT),
    ("it", "metti muto", MUTE), ("it", "silenzia la musica", MUTE),
    ("it", "riattiva l'audio", UNMUTE), ("it", "rimetti questa canzone", RESTART),
    ("it", "metti questa canzone da capo", RESTART),
    ("en", "put the music on shuffle", SHUFFLE), ("en", "shuffle off", ORDER),
    ("en", "repeat the album", ALL), ("en", "repeat off", NO_REPEAT),
    ("en", "turn the sound off", MUTE), ("en", "turn the sound back on", UNMUTE),
    ("en", "play this song again", RESTART), ("en", "start over", RESTART),
    ("de", "spiel alles durcheinander", SHUFFLE), ("de", "stumm", MUTE),
    ("de", "schalt den Ton wieder ein", UNMUTE), ("de", "mach den Ton bitte aus", MUTE),
    ("de", "spiel das Lied in Dauerschleife", ONE),
    ("de", "fang noch mal von vorne an", RESTART),
    ("fr", "mets la musique en boucle", ALL), ("fr", "éteins le son", MUTE),
    ("fr", "rallume le son", UNMUTE), ("fr", "mélange", SHUFFLE),
    ("fr", "ne répète plus", NO_REPEAT), ("fr", "rejoue cette chanson", RESTART),
    ("es", "apaga el sonido", MUTE), ("es", "silencia la música", MUTE),
    ("es", "pon el sonido", UNMUTE), ("es", "no mezcles las canciones", ORDER),
    ("es", "pon esta canción en bucle", ONE),
    # asked nicely, with the infinitive the play verbs also take
    ("it", "puoi mettere muto?", MUTE),
    ("it", "puoi mettere questa canzone da capo", RESTART),
    ("en", "can you play this song again", RESTART),
    ("de", "kannst du das Lied noch mal spielen", RESTART),
    ("fr", "tu peux mettre le son en sourdine", MUTE),
    ("es", "puedes poner la música en silencio", MUTE),
]


@pytest.mark.parametrize("lang, phrase, command", COMMANDS)
def test_the_command_reaches_the_player(router, transport, lang, phrase, command):
    reply = said(router, phrase, lang)
    assert reply.ok, reply
    assert command in transport.commands()
    assert searched(transport) == []


#: With a play verb these are titles, and stay titles.
SONGS = [
    ("it", "metti Shuffle", "Shuffle"), ("it", "metti Repeat", "Repeat"),
    ("it", "metti Mute", "Mute"), ("it", "metti Da capo", "Da capo"),
    ("it", "metti Ricomincio da qui", "Ricomincio da qui"),
    ("it", "metti Aiuto", "Aiuto"), ("it", "metti Help!", "Help!"),
    ("it", "metti Silenzio", "Silenzio"),
    # «la canzone X» is how one insists on a title
    ("it", "metti la canzone Da capo", "Da capo"),
    ("en", "play the song Again", "Again"),
    ("de", "spiel das Lied Von vorn", "vorn"),
    ("fr", "mets la chanson Depuis le début", "Depuis le début"),
    ("es", "pon la canción Desde el principio", "Desde el principio"),
    ("en", "play Shuffle", "Shuffle"), ("en", "play Repeat", "Repeat"),
    ("en", "play Mute", "Mute"), ("en", "play Help!", "Help!"),
    ("en", "play Start Me Up", "Start Me Up"), ("en", "play Again", "Again"),
    ("de", "spiel Shuffle", "Shuffle"), ("de", "spiel Hilfe", "Hilfe"),
    ("de", "spiel Stumm", "Stumm"), ("de", "spiel Da capo", "Da capo"),
    ("fr", "mets Shuffle", "Shuffle"), ("fr", "mets Help!", "Help!"),
    ("fr", "mets Aide-moi", "Aide-moi"), ("fr", "mets Silence", "Silence"),
    ("es", "pon Shuffle", "Shuffle"), ("es", "pon Ayuda", "Ayuda"),
    ("es", "pon Silencio", "Silencio"), ("es", "pon Da capo", "Da capo"),
]


@pytest.mark.parametrize("lang, phrase, title", SONGS)
def test_a_title_after_a_play_verb_is_still_looked_for(router, transport, lang,
                                                       phrase, title):
    said(router, phrase, lang)
    assert any(title.rstrip("!").lower() in s.lower() for s in searched(transport)), \
        searched(transport)
    sent = transport.commands()
    for command in (SHUFFLE, ONE, ALL, MUTE, UNMUTE, RESTART):
        assert command not in sent


def test_a_row_of_the_open_list_called_help_is_picked(router, transport):
    router.candidates = [{"title": "Help!", "url": "tidal://1.flc"},
                         {"title": "Yesterday", "url": "tidal://2.flc"}]
    router._open_list("tidal")
    assert said(router, "help", "en").ok
    assert ["playlist", "play", "tidal://1.flc"] in transport.commands()


# -- a system that cannot, or will not ----------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("capability, key, phrase", [
    ("shuffle", "no_shuffle", "shuffle"), ("repeat", "no_repeat", "repeat"),
    ("mute", "no_mute", "mute"), ("seek", "no_seek", "restart"),
    ("favorites_add", "no_favorites_add", "favorite")])
def test_a_missing_feature_is_said(lms, transport, capability, key, phrase, lang):
    sentence = {"shuffle": "shuffle", "mute": "mute", "repeat": {
        "it": "ripeti", "en": "repeat", "de": "wiederhol das Lied",
        "fr": "répète", "es": "repite"}, "restart": {
        "it": "ricomincia da capo", "en": "start over", "de": "noch mal von vorne",
        "fr": "recommence au début", "es": "empieza desde el principio"},
        "favorite": {
        "it": "aggiungi ai preferiti", "en": "add this to my favorites",
        "de": "füg das zu den Favoriten hinzu", "fr": "ajoute aux favoris",
        "es": "añádela a favoritos"}}[phrase]
    if isinstance(sentence, dict):
        sentence = sentence[lang]
    lms.capabilities = dataclasses.replace(EVERYTHING, **{capability: False})
    reply = said(Router(lms), sentence, lang)
    assert str(reply) == msg(key) and not reply.ok
    assert transport.commands() == []


class Refuses:
    """A player that answers every command with a no."""

    capabilities = EVERYTHING

    def __getattr__(self, name):
        if name == "volume_fixed" or name.startswith("_"):
            raise AttributeError(name)

        def no(*args, **kwargs):
            raise PlayerRefused("no")
        return no


@pytest.mark.parametrize("act", [
    lambda p: actions.shuffle(p, True), lambda p: actions.repeat(p, "one"),
    actions.mute, actions.unmute, actions.restart])
def test_a_refusal_is_not_an_absence(act):
    reply = act(Refuses())
    assert str(reply) == msg("err_refused") and not reply.ok


# -- start over ---------------------------------------------------------------------

def test_starting_over_from_a_pause_also_plays(lms, transport):
    transport.responses["status"] = status(mode="pause")
    assert actions.restart(lms).ok
    sent = transport.commands()
    assert sent.index(RESTART) < sent.index(["pause", "0"])


@pytest.mark.parametrize("act", [actions.restart, actions.add_favorite])
def test_nothing_playing_is_said_and_nothing_is_sent(lms, transport, act):
    transport.responses["status"] = {"mode": "stop", "playlist_loop": []}
    assert str(act(lms)) == msg("nothing_playing")
    assert {c[0] for c in transport.commands()} == {"status"}


# -- favourites ---------------------------------------------------------------------

def added(transport):
    return [c for c in transport.commands() if c[:2] == ["favorites", "add"]]


def test_the_track_playing_is_saved_once(router, transport):
    assert said(router, "aggiungi ai preferiti").ok
    assert added(transport) == [["favorites", "add", f"url:{URL}", "title:Money"]]
    transport.calls.clear()
    transport.responses["favorites"] = {"exists": 1}
    reply = said(router, "aggiungi ai preferiti")
    assert reply.ok and "già" in str(reply)
    assert added(transport) == []


@pytest.mark.parametrize("lang, phrase", [
    ("it", "puoi mettere questa canzone nei preferiti"),
    ("en", "I like this one, save it"), ("en", "can you add this to my favorites"),
    ("de", "das Lied gefällt mir, merk es dir"),
    ("fr", "peux-tu mettre cette chanson dans mes favoris"),
    ("es", "puedes poner esta canción en favoritos")])
def test_more_ways_to_keep_a_track(router, transport, lang, phrase):
    assert said(router, phrase, lang).ok
    assert len(added(transport)) == 1 and searched(transport) == []


@pytest.mark.parametrize("lang, phrase", [
    ("en", "keep it"), ("fr", "garde-la"), ("it", "salva"), ("it", "metti i preferiti"),
    ("it", "rimuovi dai preferiti"), ("en", "play my favorites"),
    ("de", "nimm das aus den Favoriten"), ("es", "me gusta esta canción")])
def test_nothing_is_saved_without_being_asked(router, transport, lang, phrase):
    said(router, phrase, lang)
    assert added(transport) == []


def test_a_radio_or_a_track_with_no_address_cannot_be_saved(router, transport):
    live = {"title": "News", "url": "http://radio.example/live"}
    for playing in (status(remote=1, playlist_loop=[live]),
                    status(playlist_loop=[{"title": "Money"}])):
        transport.responses["status"] = playing
        reply = said(router, "aggiungi ai preferiti")
        assert str(reply) == msg("favorite_unsavable") and not reply.ok
    assert added(transport) == []


def test_kid_safe_saves_nothing_it_would_not_play(lms, transport, tmp_path):
    transport.responses["status"] = status()
    transport.responses["favorites"] = {"exists": 0}
    kidsafe = KidSafe(str(tmp_path), FakeLicense(pro=True))
    kidsafe.enable("123456", "parent")
    kidsafe.edit_terms("add", "Pink Floyd", "parent")
    reply = said(Router(lms, kidsafe=kidsafe, client_id="kid"), "aggiungi ai preferiti")
    assert not reply.ok and "Pink" not in str(reply)
    assert added(transport) == []


@pytest.mark.parametrize("phrase", ["aggiungi ai preferiti", "mischia le canzoni"])
def test_an_audiobook_is_neither_saved_nor_shuffled(phrase):
    # Its address carries the shelf's key, and its files are its chapters.
    player = Player()
    router = book_playing(player, files=THREE_FILES)
    player.capabilities = EVERYTHING
    reply = said(router, phrase)
    assert str(reply) == msg("not_for_books") and not reply.ok
    assert not {"favorites_add", "shuffle"} & set(player.names())


def sent_before(commands, first, then):
    return commands.index(first) < commands.index(then)


HOBBIT_FILES = [{"url": f"http://abs/{n}.mp3", "duration": 600.0} for n in (1, 2, 3)]


def a_shelf(files=HOBBIT_FILES):
    return Composite(ShelfWithTracks({"b1": files}), Capabilities(streamable=True))


@pytest.mark.parametrize("start, first", [(0, "1"), (700, "2")])
def test_a_book_turns_off_the_shuffle_left_on(lms, transport, start, first):
    # From the beginning and from where it was left: the two ways it starts.
    a_shelf().enqueue(lms, "b1", start=start)
    assert sent_before(transport.commands(), ORDER,
                       ["playlist", "play", f"http://abs/{first}.mp3"])


@pytest.mark.parametrize("mode", ["add", "insert"])
def test_a_book_put_on_the_queue_keeps_its_order_too(lms, transport, mode):
    a_shelf().enqueue(lms, "b1", mode)
    assert transport.commands()[0] == ORDER


def test_a_book_turns_off_the_shuffle_on_music_assistant(ma, ma_transport):
    ma_playing(ma_transport)
    a_shelf().enqueue(ma, "b1")
    assert ma_transport.args_for("player_queues/shuffle")["shuffle_enabled"] is False
    assert sent_before(ma_transport.commands(), "player_queues/shuffle",
                       "player_queues/play_media")


def test_a_book_starts_even_if_the_shuffle_will_not_go_off(ma, ma_transport):
    ma_playing(ma_transport)
    ma_transport.raise_on.add("player_queues/shuffle")
    assert a_shelf().enqueue(ma, "b1") == 3
    assert "player_queues/play_media" in ma_transport.commands()


def test_the_shuffle_is_left_alone_when_there_is_no_order_to_keep(lms, transport):
    a_shelf(HOBBIT_FILES[:1]).enqueue(lms, "b1")    # one file
    a_shelf().enqueue(lms, "b1", start=1300)        # only the last one left
    a_shelf([]).enqueue(lms, "b1")                  # nothing to hear
    assert ORDER not in transport.commands()


@pytest.mark.parametrize("start, first", [(0, "1"), (700, "2"), (1300, "3")])
def test_a_book_turns_off_the_repeat_of_one_track(lms, transport, start, first):
    # Or its first file plays for ever — the last one too, when that is all
    # there is left to hear.
    transport.responses["status"] = status(**{"playlist repeat": 1})
    a_shelf().enqueue(lms, "b1", start=start)
    assert sent_before(transport.commands(), NO_REPEAT,
                       ["playlist", "play", f"http://abs/{first}.mp3"])


@pytest.mark.parametrize("said_", [{}, {"playlist repeat": 0}, {"playlist repeat": 2}])
def test_a_book_leaves_every_other_repeat_as_it_was(lms, transport, said_):
    transport.responses["status"] = status(**said_)
    a_shelf().enqueue(lms, "b1")
    assert not [c for c in transport.commands() if c[:2] == ["playlist", "repeat"]]


@pytest.mark.parametrize("mode", ["add", "insert"])
def test_the_track_playing_goes_on_repeating_when_a_book_is_queued(lms, transport, mode):
    transport.responses["status"] = status(**{"playlist repeat": 1})
    a_shelf().enqueue(lms, "b1", mode)
    assert NO_REPEAT not in transport.commands()


def test_a_repeat_that_cannot_be_read_does_not_cost_the_book(lms, transport):
    transport.raise_on.add("status")
    assert a_shelf().enqueue(lms, "b1") == 3
    assert ["playlist", "play", "http://abs/1.mp3"] in transport.commands()


@pytest.mark.parametrize("was, sent", [("one", {"repeat_mode": "off"}), ("all", None),
                                       ("off", None)])
def test_the_same_repeat_on_music_assistant(ma, ma_transport, was, sent):
    ma_playing(ma_transport)
    ma_transport.responses["player_queues/get"]["repeat_mode"] = was
    a_shelf().enqueue(ma, "b1")
    args = ma_transport.args_for("player_queues/repeat")
    assert (args and {"repeat_mode": args["repeat_mode"]}) == sent


# -- help ---------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_every_sentence_the_help_offers_works(router, transport, lang):
    set_lang(lang)
    offered = [key for _, key in actions.HELP if key != "help_play"]
    for key in offered:
        reply = said(router, msg(key), lang)
        assert reply.ok, (lang, msg(key), str(reply))
        assert searched(transport) == [], msg(key)


@pytest.mark.parametrize("lang", LANGS)
def test_help_leaves_out_what_this_system_cannot_do(lms, lang):
    set_lang(lang)
    everything = str(actions.what_to_say(lms))
    lms.capabilities = dataclasses.replace(EVERYTHING, shuffle=False, search=False)
    less = str(actions.what_to_say(lms))
    for key in ("help_shuffle", "help_play"):
        assert msg(key) in everything and msg(key) not in less
    assert msg("help_pause") in less


# -- a volume that is fixed ---------------------------------------------------------

FIXED = [{"use_volume_control": 0}, {"use_volume_control": 0, "digital_volume_control": 1},
         {"digital_volume_control": 0}]
MOVES = [{}, {"use_volume_control": 1}, {"use_volume_control": 1, "digital_volume_control": 0},
         {"digital_volume_control": 1}]
SOUND = [(lambda p: actions.change_volume(p, "down"), ["mixer", "volume", "-5"], "volume_fixed"),
         (lambda p: actions.set_volume(p, 30), ["mixer", "volume", "30"], "volume_fixed"),
         (actions.unmute, UNMUTE, "volume_fixed"), (actions.mute, MUTE, "mute_fixed")]


@pytest.mark.parametrize("fields", FIXED)
@pytest.mark.parametrize("act, command, key", SOUND)
def test_a_fixed_volume_gets_the_command_and_an_honest_reply(lms, transport, fields,
                                                             act, command, key):
    transport.responses["status"] = status(**fields)
    reply = act(lms)
    assert str(reply) == msg(key) and reply.ok
    assert transport.commands().count(command) == 1


@pytest.mark.parametrize("fields", MOVES)
def test_a_volume_that_moves_is_answered_as_before(lms, transport, fields):
    transport.responses["status"] = status(**fields)
    assert str(actions.set_volume(lms, 30)) == msg("volume_set", level=30)
    assert str(actions.mute(lms)) == msg("muted")


def test_a_reading_that_fails_does_not_fail_the_volume(lms, transport):
    transport.raise_on.add("status")
    reply = actions.set_volume(lms, 30)
    assert str(reply) == msg("volume_set", level=30) and reply.ok


def test_the_reading_is_taken_once_or_from_the_page(lms, transport):
    transport.responses["status"] = status(use_volume_control=0)
    for _ in range(3):
        actions.change_volume(lms, "up")
    assert [c[0] for c in transport.commands()].count("status") == 1
    other = lms.for_player("cc:dd")
    other.status_info()              # what an open page asks for anyway
    transport.calls.clear()
    actions.change_volume(other, "up")
    assert [c[0] for c in transport.commands()] == ["mixer"]


# -- the same on MusicAssistant ------------------------------------------------------

def ma_playing(transport, favorite=False, volume_control="native", item=True):
    transport.responses["player_queues/get"] = {
        "queue_id": "ma-player-1", "state": "playing", "elapsed_time": 100, "items": 1,
        "current_item": {"name": "Money", "duration": 382, "media_item": {
            "uri": "library://track/7", "name": "Money", "favorite": favorite,
            "media_type": "track",
            "artists": [{"name": "Pink Floyd"}]} if item else None}}
    transport.responses["player_queues/get_active_queue"] = \
        transport.responses["player_queues/get"]
    transport.responses["players/get"] = {
        "player_id": "ma-player-1", "volume_level": 40, "playback_state": "playing",
        "volume_control": volume_control}


@pytest.mark.parametrize("phrase, command, args", [
    ("mischia le canzoni", "player_queues/shuffle", {"shuffle_enabled": True}),
    ("togli lo shuffle", "player_queues/shuffle", {"shuffle_enabled": False}),
    ("ripeti questa canzone", "player_queues/repeat", {"repeat_mode": "one"}),
    ("ripeti tutto", "player_queues/repeat", {"repeat_mode": "all"}),
    ("non ripetere più", "player_queues/repeat", {"repeat_mode": "off"}),
    ("silenzia", "players/cmd/volume_mute", {"muted": True}),
    ("togli il muto", "players/cmd/volume_mute", {"muted": False}),
    ("ricomincia da capo", "players/cmd/seek", {"position": 0}),
    ("aggiungi ai preferiti", "music/favorites/add_item", {"item": "library://track/7"}),
])
def test_music_assistant_gets_its_own_command(ma, ma_transport, phrase, command, args):
    ma_playing(ma_transport)
    reply = said(Router(ma), phrase)
    assert reply.ok, reply
    sent = ma_transport.args_for(command)
    assert sent is not None, ma_transport.commands()
    assert {k: sent[k] for k in args} == args


def test_music_assistant_favourites_that_cannot_or_need_not(ma, ma_transport):
    ma_playing(ma_transport, favorite=True)
    assert "già" in str(actions.add_favorite(ma))
    assert "music/favorites/add_item" not in ma_transport.commands()


def test_a_music_assistant_item_with_no_uri_cannot_be_saved(ma, ma_transport):
    ma_playing(ma_transport, item=False)
    assert str(actions.add_favorite(ma)) == msg("favorite_unsavable")
    assert "music/favorites/add_item" not in ma_transport.commands()


@pytest.mark.parametrize("act, command, key", [
    (lambda p: actions.set_volume(p, 30), "players/cmd/volume_set", "volume_fixed"),
    (actions.mute, "players/cmd/volume_mute", "mute_fixed")])
def test_a_music_assistant_player_without_a_volume(ma, ma_transport, act, command, key):
    ma_playing(ma_transport, volume_control="none")
    reply = act(ma)
    assert str(reply) == msg(key) and reply.ok
    assert command in ma_transport.commands()
