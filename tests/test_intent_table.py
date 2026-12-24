"""Every intent, in every language, by what it does.

The packs have always been held to the same *keys* (``tests/test_english.py``),
which says a language did not forget an intent and nothing about whether the
sentence for it works. Here each key has a sentence per language and one
outcome for all of them: what reached the player, or what was looked for and
where. So an intent added to the packs fails here until it has a row, a row
until it has every language, and a language until its sentence does the same
thing as the others.

One sentence each, on purpose: the many ways of saying a thing, and the
neighbours that must not be mistaken for it, are in the files per language and
in ``test_common_phrases.py``.
"""

import re

import pytest

import actions
from conftest import FakeLicense, FakeTransport
from lang import PACKS
from lms import LMSClient
from messages import msg, set_lang
from parsing import _service_re, clean_command
from pro.kidsafe import KidSafe
from router import Router
from test_common_phrases import (DOWN, NEXT, PAUSE, PREV, UP, controls,
                                 searched, volume)
from test_spoken_intents import HOBBIT, THREE_FILES, Player, book_playing, shelf_of

RESUME = ["pause", "0"]

#: Keys a language has only if its grammar needs them.
OPTIONAL = {"generic_play_suffix"}


class World:
    """One conversation, ready for its sentence. The set-ups below open what
    some intents need open: a list, a question, a mood, a book."""

    def __init__(self, make_feed, tmp_path):
        self.transport = FakeTransport()
        for service in ("tidal", "qobuz"):
            self.transport.responses[service] = make_feed(
                categories={"Songs": "S", "Albums": "AL", "Artists": "AR",
                            "Playlists": "P"},
                items={"S": [{"isaudio": 1, "url": f"{service}://42.flc",
                              "name": "Time"}]})
        self.transport.responses["status"] = {
            "mode": "play", "time": 100, "mixer volume": 40, "playlist_tracks": 1,
            "playlist_loop": [{"title": "Money", "artist": "Pink Floyd",
                               "duration": 9000}]}
        self.transport.responses["genres"] = {"genres_loop": [
            {"id": 2, "genre": "Ambient"}, {"id": 6, "genre": "Chillout"}]}
        self.tmp_path = tmp_path
        self.router = Router(LMSClient(base_url="http://lms.local:9000",
                                       player_id="aa:bb", transport=self.transport))
        self.player = None
        self.answered = []

    def say(self, phrase, lang):
        set_lang(lang)
        self.reply = self.router.handle(phrase, lang=lang)
        set_lang(lang)      # what the expectations are read in

    # -- what may have to be open first
    def a_list(self):
        self.router.candidates = [{"title": "Time", "url": "tidal://1.flc"},
                                  {"title": "Money", "url": "tidal://2.flc"}]
        self.router._open_list("tidal")

    def a_question(self):
        self.router._offer("?", lambda: self.answered.append(True)
                           or actions.ActionResult("ok", ok=True))

    def a_mood(self):
        self.say("metti qualcosa di rilassante", "it")
        self.transport.calls.clear()

    def a_parent(self):
        kidsafe = KidSafe(str(self.tmp_path), FakeLicense(pro=True))
        kidsafe.enable("123456", "parent")
        kidsafe.edit_terms("add", "Eminem", "parent")
        self.router = Router(self.router.lms, kidsafe=kidsafe, client_id="parent")

    def a_book(self):
        self.player = Player()
        self.router = book_playing(self.player, files=THREE_FILES)
        self.player.index = 1      # the second file of three, so both ways are open

    def a_shelf(self):
        self.player = Player()
        self.router = Router(self.player, books=shelf_of(HOBBIT))


# -- outcomes --------------------------------------------------------------------

def reaches_the_player(command):
    def check(w):
        assert w.reply.ok, w.reply
        assert controls(w.transport) == [command]
        assert searched(w.transport) == []
    return check


def looks_for(what, category=None, service="tidal", local=False):
    """``what`` is searched for: in the library, or in a service's category."""
    def check(w):
        assert controls(w.transport) == []
        assert set(searched(w.transport)) == {what}
        asked = {c[0] for c in w.transport.commands()
                 if any(str(p).startswith("search:") for p in c)}
        assert (service not in asked) if local else asked == {service}
        if category:
            assert any(f"item_id:{category}" in c for c in w.transport.commands())
    return check


def queues(mode):
    def check(w):
        assert w.reply.ok, w.reply
        assert ["playlist", mode, "tidal://42.flc"] in w.transport.commands()
        assert searched(w.transport)[0] == "Time"
    return check


def sends(*command):
    def check(w):
        sent = [c for c in w.transport.commands() if c[:len(command)] == list(command)]
        assert sent, w.transport.commands()
        assert controls(w.transport) == []
    return check


def picks(url):
    def check(w):
        assert w.reply.ok, w.reply
        assert ["playlist", "play", url] in w.transport.commands()
        assert searched(w.transport) == []
    return check


def answers(yes):
    def check(w):
        assert w.reply.ok and w.router.offer is None
        assert w.answered == ([True] if yes else [])
    return check


def says(*parts):
    def check(w):
        assert controls(w.transport) == [] and searched(w.transport) == []
        for part in parts:
            assert part in str(w.reply), w.reply
    return check


def replies(key, ok, **fields):
    def check(w):
        assert str(w.reply) == msg(key, **fields) and w.reply.ok is ok
        assert w.transport.commands() == []
    return check


def blocks(terms):
    def check(w):
        assert w.reply.ok and w.router.kidsafe.terms() == terms
    return check


def asks_for_a_level(w):
    assert str(w.reply) == msg("volume_range") and not w.reply.ok


def on_the_player(*names, reply=None):
    """For the sentences about books, which run on a transport of their own."""
    def check(w):
        assert w.reply.ok, w.reply
        assert [n for n in w.player.names() if n in (
            "seek", "play_tracks", "next_track", "previous_track", "pause")] == list(names)
        if reply:
            key, fields = reply
            assert str(w.reply) == msg(key, **fields)
    return check


def seeks(to):
    def check(w):
        assert w.reply.ok and controls(w.transport) == [["time", to]]
    return check


# -- the table: key -> (what has to be open, the outcome, a sentence each) ---------

INTENTS = {}


def intent(key, does, given=None, **says_):
    assert key not in INTENTS, key
    INTENTS[key] = (given, does, says_)


# transport
intent("is_play", looks_for("Don't Stop Me Now"),
       it="metti Don't Stop Me Now", en="play Don't Stop Me Now",
       de="spiel Don't Stop Me Now", fr="mets Don't Stop Me Now",
       es="pon Don't Stop Me Now")
intent("pause_explicit", reaches_the_player(PAUSE),
       it="metti in pausa", en="put it on pause", de="hör auf",
       fr="mets en pause", es="pon la música en pausa")
intent("pause", reaches_the_player(PAUSE),
       it="ferma la musica", en="stop the music", de="stopp",
       fr="arrête la musique", es="quita la música")
intent("resume_explicit", reaches_the_player(RESUME),
       it="play", en="play", de="weiter", fr="reprends", es="sigue")
intent("resume", reaches_the_player(RESUME),
       it="riprendi la musica", en="keep going", de="Musik fortsetzen",
       fr="continue la musique", es="reanuda la música")
intent("next", reaches_the_player(NEXT),
       it="avanti", en="skip", de="überspringen", fr="suivant", es="salta")
intent("prev", reaches_the_player(PREV),
       it="indietro", en="go back", de="zurück", fr="reviens", es="atrás")
intent("next_explicit", reaches_the_player(NEXT),
       it="metti la prossima canzone", en="play the next song",
       de="spiel das nächste Lied", fr="mets la chanson suivante",
       es="pon la siguiente canción")
intent("prev_explicit", reaches_the_player(PREV),
       it="metti la canzone precedente", en="play the previous song",
       de="spiel das vorherige Lied", fr="mets la chanson précédente",
       es="pon la canción de antes")
intent("vol_up", reaches_the_player(UP),
       it="alza il volume", en="turn up the volume", de="Lautstärke höher",
       fr="monte le son", es="sube el volumen")
intent("vol_down", reaches_the_player(DOWN),
       it="abbassa il volume", en="turn down the volume",
       de="Lautstärke runter", fr="baisse le son", es="baja el volumen")
intent("vol_up_loose", reaches_the_player(UP),
       it="più forte", en="louder", de="lauter", fr="plus fort", es="más fuerte")
intent("vol_down_loose", reaches_the_player(DOWN),
       it="più piano", en="quieter", de="leiser", fr="moins fort", es="más bajo")
intent("vol_set", reaches_the_player(volume(30)),
       it="volume a trenta", en="set the volume to thirty",
       de="Lautstärke auf dreißig", fr="mets le volume à trente",
       es="pon el volumen a treinta")
intent("vol_ask", asks_for_a_level,
       it="metti il volume come prima", en="put the volume where it was",
       de="stell die Lautstärke auf irgendwas", fr="mets le son comme avant",
       es="pon el volumen como antes")
intent("sleep", reaches_the_player(["sleep", "1800"]),
       it="spegni tra 30 minuti", en="stop in 30 minutes",
       de="hör in 30 Minuten auf", fr="arrête dans 30 minutes",
       es="apaga en 30 minutos")
intent("sleep_first", reaches_the_player(["sleep", "1800"]),
       it="tra mezz'ora ferma la musica", en="in half an hour stop the music",
       de="in einer halben Stunde die Musik ausschalten",
       fr="dans une demi-heure arrête la musique",
       es="en media hora apaga la música")
intent("sleep_cancel", reaches_the_player(["sleep", "0"]),
       it="annulla il timer", en="cancel the timer", de="lösche den Timer",
       fr="annule la minuterie", es="cancela el temporizador")
intent("nowplaying", says("Money", "Pink Floyd"),
       it="che canzone è questa", en="what's this song", de="was läuft gerade",
       fr="c'est quoi cette chanson", es="qué canción es esta")
intent("nowplaying_explicit", says("Money", "Pink Floyd"),
       it="chi suona adesso", en="who's playing", de="wer spielt das",
       fr="qui joue ça", es="quién toca esto")
intent("negated", replies("router_fallback", False),
       it="non mettere Time", en="don't play Time",
       de="mach die Musik nicht aus", fr="ne mets pas Time", es="no pongas Time")

# queue
intent("queue_add", queues("add"),
       it="aggiungi Time alla coda", en="add Time to the queue",
       de="füge Time zur Warteschlange hinzu", fr="ajoute Time à la file d'attente",
       es="añade Time a la cola")
intent("queue_insert", queues("insert"),
       it="metti Time dopo questa", en="play Time next",
       de="spiel Time als nächstes", fr="mets Time après celle-ci",
       es="pon Time después de esta")
intent("queue_clear", sends("playlist", "clear"),
       it="svuota la coda", en="clear the queue", de="leere die Warteschlange",
       fr="vide la file d'attente", es="vacía la cola")
intent("queue_list", sends("status"),
       it="cosa c'è in coda", en="what's in the queue",
       de="was ist in der Warteschlange", fr="qu'est-ce qu'il y a dans la file",
       es="qué hay en la cola")

# what to play
intent("generic_play", looks_for("Time"),
       it="metti Time", en="play Time", de="spiel Time", fr="mets Time",
       es="pon Time")
intent("generic_play_suffix", looks_for("Time"),
       en="put Time on", de="leg Time auf")
intent("album", looks_for("Animals", "AL"),
       it="metti l'album Animals", en="play the album Animals",
       de="leg das Album Animals auf", fr="mets l'album Animals",
       es="pon el álbum Animals")
intent("playlist", looks_for("Jazz", "P"),
       it="metti la playlist Jazz", en="play the playlist Jazz",
       de="spiel die Playlist Jazz", fr="mets la playlist Jazz",
       es="pon la lista Jazz")
intent("artist", looks_for("Queen", "AR"),
       it="metti le canzoni dei Queen", en="play songs by Queen",
       de="spiel Lieder von Queen", fr="mets des chansons de Queen",
       es="pon canciones de Queen")
intent("toptracks", looks_for("Queen", "AR"),
       it="quali sono i brani più ascoltati dei Queen",
       en="top tracks by Queen", de="die besten Lieder von Queen",
       fr="les meilleures chansons de Queen", es="las mejores canciones de Queen")
intent("albums_list", looks_for("Queen", local=True),
       it="quali album ho dei Queen", en="which albums do I have by Queen",
       de="welche Alben habe ich von Queen", fr="quels albums j'ai de Queen",
       es="qué álbumes tengo de Queen")
intent("local_prefix", looks_for("Time", local=True),
       it="dalla mia musica metti Time", en="from my music play Time",
       de="aus meiner Musik spiel Time", fr="dans ma musique mets Time",
       es="de mi música pon Time")
intent("local_suffix", looks_for("Time", local=True),
       it="metti Time dalla mia musica", en="play Time from my music",
       de="spiel Time aus meiner Musik", fr="mets Time dans ma musique",
       es="pon Time de mi música")
intent("service", looks_for("Time", service="qobuz"),
       it="da qobuz metti Time", en="from qobuz play Time",
       de="auf qobuz spiel Time", fr="sur qobuz mets Time",
       es="en qobuz pon Time")
intent("service_suffix", looks_for("Time", service="qobuz"),
       it="metti Time da qobuz", en="play Time on qobuz",
       de="spiel Time auf qobuz", fr="mets Time sur qobuz",
       es="pon Time en qobuz")
intent("favorites", sends("favorites"),
       it="metti i miei preferiti", en="play my favourites",
       de="spiel meine Favoriten", fr="mets mes favoris", es="pon mis favoritos")
intent("radio", sends("favorites"),
       it="metti la radio Capital", en="play the radio Capital",
       de="spiel das Radio Capital", fr="mets la radio Capital",
       es="pon la radio Capital")


def in_the_mood(w):
    """Some relaxing genre of the library's own was loaded, and nothing else."""
    loads = [c for c in w.transport.commands() if c[0] == "playlistcontrol"]
    assert w.reply.ok and len(loads) == 1, w.transport.commands()
    assert controls(w.transport) == [] and searched(w.transport) == []


def another_mood(w):
    in_the_mood(w)
    assert len(set(w.router.mood["used"])) == 2     # not the one it just played


intent("mood", in_the_mood,
       it="metti qualcosa di rilassante", en="play something relaxing",
       de="spiel etwas Entspannendes", fr="mets quelque chose de relaxant",
       es="pon algo relajante")
intent("mood_another", another_mood, World.a_mood,
       it="un'altra", en="another one", de="was anderes", fr="une autre", es="otra")

# answers to what was just said
SECOND = picks("tidal://2.flc")
intent("choose_number", SECOND, World.a_list,
       it="metti la numero due", en="play number two", de="nimm die Nummer zwei",
       fr="mets la numéro deux", es="pon la número dos")
intent("choose_article", SECOND, World.a_list,
       it="la seconda", en="the second one", de="die zweite", fr="la deuxième",
       es="la segunda")
intent("choose_bare", SECOND, World.a_list,
       it="metti due", en="play two", de="spiel zwei", fr="mets deux", es="pon dos")
intent("name_pick", SECOND, World.a_list,
       it="metti Money", en="play Money", de="spiel Money", fr="mets Money",
       es="pon Money")
intent("yes", answers(True), World.a_question,
       it="sì", en="yes", de="ja", fr="oui", es="sí")
intent("no", answers(False), World.a_question,
       it="no", en="no", de="nein", fr="non", es="no")

# kid-safe
intent("block_add", blocks(["Eminem", "Queen"]), World.a_parent,
       it="blocca Queen", en="block Queen", de="sperre Queen", fr="bloque Queen",
       es="bloquea Queen")
intent("block_remove", blocks([]), World.a_parent,
       it="sblocca Eminem", en="unblock Eminem", de="entsperre Eminem",
       fr="débloque Eminem", es="desbloquea Eminem")
intent("block_list", says("Eminem"), World.a_parent,
       it="cosa è bloccato", en="what's blocked", de="was ist gesperrt",
       fr="qu'est-ce qui est bloqué", es="qué hay bloqueado")

# how the music plays
def saves_what_plays(w):
    assert w.reply.ok, w.reply
    assert str(w.reply) == msg("favorite_added", name=msg(
        "label_title_artist", title="Money", artist="Pink Floyd"))
    assert ["favorites", "add", "url:file:///money.flac",
            "title:Money"] in w.transport.commands()
    assert controls(w.transport) == [] and searched(w.transport) == []


def a_saved_track(w):
    w.transport.responses["status"]["playlist_loop"][0]["url"] = "file:///money.flac"
    w.transport.responses["favorites"] = {"exists": 0}


intent("shuffle_on", sends("playlist", "shuffle", "1"),
       it="metti in ordine casuale", en="shuffle", de="misch die Lieder",
       fr="mets en aléatoire", es="mezcla las canciones")
intent("shuffle_off", sends("playlist", "shuffle", "0"),
       it="togli la riproduzione casuale", en="turn off shuffle",
       de="Zufallswiedergabe aus", fr="arrête la lecture aléatoire",
       es="quita el modo aleatorio")
intent("repeat_one", sends("playlist", "repeat", "1"),
       it="ripeti questa canzone", en="put this song on repeat",
       de="wiederhol das Lied", fr="mets cette chanson en boucle",
       es="repite esta canción")
intent("repeat_all", sends("playlist", "repeat", "2"),
       it="ripeti tutto", en="repeat everything", de="wiederhol alles",
       fr="répète tout", es="repite todo")
intent("repeat_off", sends("playlist", "repeat", "0"),
       it="smetti di ripetere", en="stop repeating", de="Wiederholung aus",
       fr="arrête de répéter", es="deja de repetir")
intent("mute", reaches_the_player(["mixer", "muting", "1"]),
       it="togli l'audio", en="mute", de="mach den Ton aus",
       fr="coupe le son", es="quita el sonido")
intent("unmute", reaches_the_player(["mixer", "muting", "0"]),
       it="togli il muto", en="unmute", de="Ton wieder an",
       fr="remets le son", es="vuelve a poner el sonido")
intent("restart", seeks("0"),
       it="ricomincia da capo", en="start this song over",
       de="noch mal von vorne", fr="recommence depuis le début",
       es="empieza desde el principio")
intent("favorite_add", saves_what_plays, a_saved_track,
       it="aggiungi ai preferiti", en="add this to my favourites",
       de="füg das zu den Favoriten hinzu", fr="ajoute aux favoris",
       es="añádela a favoritos")
intent("favorite_other", replies("favorite_only_current", False),
       it="aggiungi Time ai preferiti", en="add Time to my favourites",
       de="füg Time zu den Favoriten hinzu", fr="ajoute Time aux favoris",
       es="añade Time a favoritos")
intent("help", says(),
       it="cosa sai fare", en="what can you do", de="was kannst du",
       fr="qu'est-ce que tu sais faire", es="qué puedes hacer")

# within a track, and books
intent("seek_fwd", seeks("130"),
       it="vai avanti di 30 secondi", en="go forward 30 seconds",
       de="spul 30 Sekunden vor", fr="avance de 30 secondes",
       es="avanza 30 segundos")
intent("seek_back", seeks("70"),
       it="torna indietro di 30 secondi", en="go back 30 seconds",
       de="spul 30 Sekunden zurück", fr="recule de 30 secondes",
       es="retrocede 30 segundos")
intent("speed", replies("no_speed", False),
       it="metti a velocità 1.5", en="set the speed to 1.5",
       de="Geschwindigkeit 1,5", fr="vitesse 1,5", es="velocidad 1,5")
PLAYS_THE_BOOK = on_the_player("play_tracks", reply=(
    "book_playing_by", {"title": "Lo Hobbit", "author": "J.R.R. Tolkien"}))
intent("audiobook", PLAYS_THE_BOOK, World.a_shelf,
       it="metti l'audiolibro Lo Hobbit", en="play the audiobook Lo Hobbit",
       de="spiel das Hörbuch Lo Hobbit", fr="mets le livre audio Lo Hobbit",
       es="pon el audiolibro Lo Hobbit")
intent("resume_book", PLAYS_THE_BOOK, World.a_shelf,
       it="riprendi il libro Lo Hobbit", en="resume the book Lo Hobbit",
       de="setz das Hörbuch Lo Hobbit fort", fr="reprends le livre Lo Hobbit",
       es="reanuda el libro Lo Hobbit")
intent("chapter_which",
       on_the_player(reply=("chapter_now", {"n": 2, "total": 3})), World.a_book,
       it="a che capitolo sono", en="what chapter am I on",
       de="bei welchem Kapitel bin ich", fr="à quel chapitre je suis",
       es="en qué capítulo estoy")
intent("chapter_next",
       on_the_player("play_tracks", reply=("chapter_playing", {"n": 3, "total": 3})),
       World.a_book,
       it="prossimo capitolo", en="next chapter", de="nächstes Kapitel",
       fr="chapitre suivant", es="siguiente capítulo")
intent("chapter_prev",
       on_the_player("play_tracks", reply=("chapter_playing", {"n": 1, "total": 3})),
       World.a_book,
       it="capitolo precedente", en="previous chapter", de="vorheriges Kapitel",
       fr="chapitre précédent", es="capítulo anterior")


# -- and the tests ---------------------------------------------------------------

def test_every_intent_has_a_sentence_in_every_language():
    missing = []
    for code, pack in PACKS.items():
        for key in pack.PATTERNS:
            if code not in INTENTS.get(key, (None, None, {}))[2]:
                missing.append(f"{key} ({code})")
    assert not missing, (
        f"add to the table above what these do, and how they are said: {missing}")


def test_the_table_has_no_intent_the_packs_dropped():
    for key, (_given, _does, sentences) in INTENTS.items():
        having = {code for code, pack in PACKS.items() if key in pack.PATTERNS}
        assert having == set(sentences), key
        assert having == set(PACKS) or key in OPTIONAL, key


@pytest.mark.parametrize("key, lang", [
    (key, lang) for key, (_g, _d, sentences) in INTENTS.items() for lang in sentences])
def test_it_does_what_it_says_in(key, lang, make_feed, tmp_path):
    given, does, sentences = INTENTS[key]
    phrase = sentences[lang]
    pattern = PACKS[lang].PATTERNS[key]
    said = clean_command(phrase, lang)
    if isinstance(pattern, str):
        pattern = re.compile(pattern.format(s=_service_re("qobuz")), re.I)
    assert pattern.search(said), f"«{phrase}» is no example of {key}"
    world = World(make_feed, tmp_path)
    if given:
        given(world)
    world.say(phrase, lang)
    does(world)
