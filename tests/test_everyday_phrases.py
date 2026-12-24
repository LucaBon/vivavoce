"""More everyday sentences, in five languages: the ones Phase 1 collected.

``test_common_phrases.py`` is the same idea and the same rule — what counts is
what reaches the player, and beside every widened pattern stand the titles
that must not move. It is a file of its own because of what it adds: requests
that are an artist or a title depending on what the catalogue holds
(«qualcosa dei Pink Floyd» and «Qualcosa di grande»), which need a shelf with
records on it rather than an empty service.
"""

import os
import sys

import pytest

import actions
from messages import msg, set_lang
from router import Router
from spans import spoken_level
from test_common_phrases import (DOWN, NEXT, PAUSE, PREV, UP, controls,
                                 router, searched, volume)  # noqa: F401

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "docs", "demo"))
import hifi  # noqa: E402

LANGS = ("it", "en", "de", "fr", "es")


# -- commands ------------------------------------------------------------------
@pytest.mark.parametrize("lang, phrase, command", [
    # the volume, with nobody naming it
    ("it", "abbassa", DOWN), ("it", "abbassa un po'", DOWN),
    ("it", "abbassa un pò", DOWN), ("it", "abbassala", DOWN),
    ("it", "alza un pochino", UP), ("it", "alza ancora un po'", UP),
    ("en", "turn down a bit", DOWN), ("en", "turn that up", UP),
    ("en", "lower it a little", DOWN),
    ("de", "dreh mal auf", UP), ("de", "dreh ein bisschen runter", DOWN),
    ("de", "dreh die Musik mal runter", DOWN),
    ("fr", "baisse", DOWN), ("fr", "baisse un peu", DOWN),
    ("fr", "monte encore un peu", UP), ("fr", "baisse-le", DOWN),
    ("es", "baja un poco", DOWN), ("es", "bájale", DOWN),
    ("es", "súbele un poquito", UP), ("es", "sube más", UP),
    # a complaint is a command
    ("it", "è troppo forte", DOWN), ("it", "troppo forte", DOWN),
    ("it", "la musica è troppo alta", DOWN), ("it", "è troppo basso", UP),
    ("it", "non si sente niente", UP),
    ("en", "it's too loud", DOWN), ("en", "the music is way too loud", DOWN),
    ("en", "it's too quiet", UP), ("en", "I can't hear it", UP),
    ("de", "das ist zu laut", DOWN), ("de", "die Musik ist zu leise", UP),
    ("de", "viel zu laut", DOWN),
    ("fr", "c'est trop fort", DOWN), ("fr", "c'est pas assez fort", UP),
    ("fr", "la musique est trop forte", DOWN),
    ("es", "está muy alto", DOWN), ("es", "la música está demasiado alta", DOWN),
    ("es", "se oye muy bajo", UP),
    # half, full, as low as it goes
    ("it", "volume a metà", volume(50)), ("it", "a metà volume", volume(50)),
    ("it", "metti il volume al massimo", volume(100)),
    ("it", "volume massimo", volume(100)), ("it", "volume al minimo", volume(0)),
    ("it", "alza al massimo", volume(100)), ("it", "abbassa a 20", volume(20)),
    ("en", "half volume", volume(50)), ("en", "full volume", volume(100)),
    ("en", "set the volume to half", volume(50)),
    ("en", "turn the volume up to the max", volume(100)),
    ("en", "play it at full volume", volume(100)),
    ("en", "turn it all the way up", volume(100)),
    ("de", "halbe Lautstärke", volume(50)), ("de", "volle Lautstärke", volume(100)),
    ("de", "Lautstärke auf die Hälfte", volume(50)),
    ("de", "stell die Lautstärke auf Maximum", volume(100)),
    ("de", "mach die Musik auf volle Lautstärke", volume(100)),
    ("fr", "volume à la moitié", volume(50)), ("fr", "mets le son à fond", volume(100)),
    ("fr", "mets le volume au maximum", volume(100)),
    ("fr", "mets la musique à fond", volume(100)), ("fr", "à mi-volume", volume(50)),
    ("es", "volumen a la mitad", volume(50)), ("es", "a medio volumen", volume(50)),
    ("es", "pon el volumen al máximo", volume(100)),
    ("es", "a todo volumen", volume(100)), ("es", "sube a tope", volume(100)),
    # skip and back
    ("it", "cambia canzone", NEXT), ("it", "metti un'altra canzone", NEXT),
    ("it", "rimetti quella di prima", PREV), ("it", "metti quella dopo", NEXT),
    ("en", "change the song", NEXT), ("en", "play another song", NEXT),
    ("en", "play the one before", PREV),
    ("de", "ein anderes Lied", NEXT), ("de", "spiel ein anderes Lied", NEXT),
    ("de", "spiel das Lied davor", PREV),
    ("fr", "change de chanson", NEXT), ("fr", "mets une autre chanson", NEXT),
    ("fr", "remets celle d'avant", PREV),
    ("es", "cambia de canción", NEXT), ("es", "pon otra canción", NEXT),
    ("es", "vuelve a poner la de antes", PREV),
    # and carrying on
    ("en", "carry on", ["pause", "0"]), ("en", "keep playing", ["pause", "0"]),
    # the split verb with a delay in it is a timer, not a stop
    ("de", "mach die Musik in 30 Minuten aus", ["sleep", "1800"]),
    ("de", "mach in einer halben Stunde aus", ["sleep", "1800"]),
    ("de", "mach das Radio in einer Stunde aus", ["sleep", "3600"]),
])
def test_what_reaches_the_player(router, transport, lang, phrase, command):
    reply = router.handle(phrase, lang=lang)
    assert reply.ok, f"«{phrase}»: {reply}"
    assert controls(transport) == [command], f"«{phrase}»: {reply}"
    assert searched(transport) == []


@pytest.mark.parametrize("lang, phrase, command", [
    ("de", "mach die Musik aus", PAUSE), ("de", "mach das Radio aus", PAUSE),
    ("de", "mach die Musik in der Küche aus", PAUSE),
    ("de", "mach die Musik leiser", DOWN),
    ("it", "abbassa il volume a 20", volume(20)),
    ("es", "baja la música", DOWN),
])
def test_the_commands_beside_them_have_not_moved(router, transport, lang, phrase, command):
    router.handle(phrase, lang=lang)
    assert controls(transport) == [command]


def test_a_german_delay_half_read_does_not_stop_the_music(router, transport):
    router.handle("mach die Musik in zwei Stunden und so aus", lang="de")
    assert controls(transport) == []


@pytest.mark.parametrize("lang, phrase", [
    ("it", "metti il volume come prima"), ("it", "metti il volume"),
    ("it", "volume a caso"), ("en", "set the volume to something nice"),
    ("en", "put the volume where it was"),
    ("de", "stell die Lautstärke auf irgendwas"),
    ("fr", "mets le son comme avant"), ("es", "pon el volumen como antes"),
])
def test_a_volume_nobody_could_read_is_never_a_song(router, transport, lang, phrase):
    reply = router.handle(phrase, lang=lang)
    set_lang(lang)
    assert str(reply) == msg("volume_range") and not reply.ok
    assert transport.commands() == []


@pytest.mark.parametrize("said, level", [
    ("trenta", 30), ("la metà", 50), ("meta", 50), ("die Hälfte", 50),
    ("the max", 100), ("à fond", 100), ("máximo", 100), ("minimum", 0),
    ("come prima", None), ("", None), (None, None),
])
def test_a_spoken_level(said, level):
    assert spoken_level(said) == level


# -- questions -----------------------------------------------------------------
@pytest.mark.parametrize("lang, phrase", [
    ("it", "chi canta"), ("it", "chi canta questa canzone"),
    ("it", "di chi è questa canzone"), ("it", "di chi è"),
    ("it", "come si chiama questa canzone"), ("it", "come si intitola"),
    ("it", "qual è il titolo di questa canzone"), ("it", "chi è il cantante"),
    ("en", "whose song is this"), ("en", "who's the singer"),
    ("en", "what is this song called"), ("en", "what's the name of this song"),
    ("en", "who sang this"),
    ("de", "von wem ist das Lied"), ("de", "von wem ist das"),
    ("de", "wie heißt das Lied"), ("de", "wie heisst dieser Song"),
    ("de", "wer ist der Sänger"),
    ("fr", "c'est de qui cette chanson"), ("fr", "c'est de qui"),
    ("fr", "c'est qui le chanteur"), ("fr", "c'est qui qui chante"),
    ("fr", "comment s'appelle cette chanson"), ("fr", "de qui est cette chanson"),
    ("es", "cómo se llama esta canción"), ("es", "cual es el titulo"),
    ("es", "quién es el cantante"),
])
def test_asking_what_is_on(router, transport, lang, phrase):
    reply = router.handle(phrase, lang=lang)
    set_lang(lang)
    assert str(reply) == msg("now_playing_by", title="Cap. 1", artist="PF")
    assert controls(transport) == [] and searched(transport) == []


# -- what is looked for: album nouns, asking verbs, filler ---------------------
@pytest.mark.parametrize("lang, phrase, wanted", [
    ("it", "metti il disco Animals", "Animals"), ("it", "metti il cd Animals", "Animals"),
    ("en", "play the record Animals", "Animals"),
    ("en", "put the album Animals on", "Animals"),
    ("en", "put the Animals album on", "the Animals"),
    ("de", "leg die Platte Animals auf", "Animals"),
    ("de", "spiel die CD Animals", "Animals"),
    ("de", "ich möchte das Album Animals hören", "Animals"),
    ("fr", "mets le vinyle Animals", "Animals"), ("es", "pon el cd Animals", "Animals"),
    # the asking verbs
    ("it", "puoi mettere Time", "Time"), ("it", "mi fai sentire Time", "Time"),
    ("en", "I'd like to hear Time", "Time"), ("en", "let's hear Time", "Time"),
    ("de", "ich würde gern Time hören", "Time"),
    ("de", "ich möchte gerne Time hören", "Time"),
    ("de", "kannst du Time spielen", "Time"), ("de", "lass Time laufen", "Time"),
    ("de", "ich hätte gern Time", "Time"),
    ("fr", "fais-moi écouter Time", "Time"), ("fr", "tu peux mettre Time", "Time"),
    ("fr", "j'ai envie d'écouter Time", "Time"),
    ("es", "me gustaría escuchar Time", "Time"), ("es", "puedes poner Time", "Time"),
    # (a bare artist: only the reading of it is asserted here)
    ("de", "ich würde gern Queen hören", "Queen"), ("de", "mach mal Queen an", "Queen"),
    ("fr", "fais-moi écouter Édith Piaf", "Édith Piaf"),
    # filler belongs to the verb
    ("de", "spiel mal Time", "Time"), ("de", "mach mal Time an", "Time"),
    ("de", "spiel mir Time", "Time"), ("de", "spiel mir mal Time", "Time"),
    ("en", "play me the album Animals", "Animals"),
])
def test_what_is_looked_for(router, transport, lang, phrase, wanted):
    router.handle(phrase, lang=lang)
    assert controls(transport) == []
    assert set(searched(transport)) == {wanted}, phrase


@pytest.mark.parametrize("lang, phrase, wanted", [
    ("it", "metti Disco Inferno", "Disco Inferno"),
    ("it", "metti Alza la testa", "Alza la testa"),
    ("it", "metti Troppo forte", "Troppo forte"),
    # (a connector inside a title goes out of the search text, as it always has)
    ("it", "metti Il volume delle tue bugie", "Il volume tue bugie"),
    ("it", "metti Chi canta per te", "Chi canta per te"),
    ("it", "metti Una canzone per te", "Una canzone per te"),
    ("en", "play Me and Bobby McGee", "Me and Bobby McGee"),
    ("en", "play Me Porto Bonito", "Me Porto Bonito"),
    ("en", "play Too Loud", "Too Loud"), ("en", "play Full Volume", "Full Volume"),
    ("en", "play Carry On", "Carry On"),
    ("en", "play Record Shop", "Record Shop"),
    ("en", "play Another Song About You", "Another Song About You"),
    ("en", "put The White Album on", "The White Album"),
    ("en", "play A Little Respect", "A Little Respect"),
    ("de", "spiel Mal sehen", "Mal sehen"),
    ("de", "spiel Mir geht's gut", "Mir geht's gut"),
    ("de", "spiel Mir fehlen die Worte", "Mir fehlen die Worte"),
    ("de", "leg Die Platte auf", "Die Platte"),
    ("it", "metti Una canzone d'amore", "Una canzone d'amore"),
    ("fr", "mets Une chanson douce", "Une chanson douce"),
    ("de", "spiel Zu laut", "Zu laut"),
    ("de", "spiel Wie heißt du", "Wie heißt du"),
    ("fr", "mets Monte le son", "Monte le son"),
    ("fr", "mets Trop fort", "Trop fort"),
    ("fr", "mets Comment s'appelle ta mère", "Comment s'appelle ta mère"),
    ("es", "pon Disco Inferno", "Disco Inferno"),
    ("es", "pon Baja la guardia", "Baja la guardia"),
    ("es", "pon Otra canción de cuna", "Otra canción cuna"),
])
def test_a_title_beside_them_is_still_a_title(router, transport, lang, phrase, wanted):
    router.handle(phrase, lang=lang)
    assert controls(transport) == []
    assert wanted in searched(transport), (phrase, searched(transport))


@pytest.mark.parametrize("lang, phrase", [
    ("en", "let me hear you"), ("en", "let's hear it for the boy"),
    ("de", "kannst du mich hören"), ("de", "könntest du uns hören"),
])
def test_an_asking_verb_that_names_nothing_starts_nothing(router, transport, lang, phrase):
    assert not router.handle(phrase, lang=lang).ok
    assert controls(transport) == [] and searched(transport) == []


# -- some of an artist, or a record called that --------------------------------
SHELF = (
    ("Time", "Pink Floyd", "The Dark Side of the Moon", 413),
    ("Money", "Pink Floyd", "The Dark Side of the Moon", 382),
    ("Come Together", "The Beatles", "Abbey Road", 259),
    ("Something", "The Beatles", "Abbey Road", 182),
    ("Bohemian Rhapsody", "Queen", "A Night at the Opera", 354),
    ("We Will Rock You", "Queen", "News of the World", 122),
    ("Some Might Say", "Oasis", "Morning Glory", 329),
    ("Something for Nothing", "Rush", "2112", 240),
    ("Qualcosa di grande", "Lunapop", "Squerez?", 235),
    ("50 Special", "Lunapop", "Squerez?", 220),
    ("Non mi rompete", "Banco del Mutuo Soccorso", "Io sono nato libero", 300),
    ("Quelque chose de Tennessee", "Johnny Hallyday", "Rock'n'roll attitude", 253),
    ("Tennessee Waltz", "Tennessee", "Country", 180),
    ("Du hast", "Rammstein", "Sehnsucht", 234),
    ("Algo de mí", "Camilo Sesto", "Algo de mí", 219),
    ("A mi manera", "Vicente Fernández", "A mi manera", 200),
    ("A Dios le pido", "Juanes", "Un día normal", 205),
    ("By the Way", "Red Hot Chili Peppers", "By the Way", 217),
)


@pytest.fixture
def shelf(monkeypatch):
    monkeypatch.setattr(hifi, "CATALOGUE", SHELF)
    lms = hifi.DemoHifi(now=lambda: 1000.0)
    lms.router = Router(lms, default_service=None, services=())
    return lms


def queue(lms):
    return [(t["title"], t["artist"]) for t in lms._queue]


@pytest.mark.parametrize("lang, phrase, artist", [
    ("it", "metti qualcosa dei Pink Floyd", "Pink Floyd"),
    ("it", "metti un po' di Pink Floyd", "Pink Floyd"),
    ("it", "metti un pò dei Queen", "Queen"),
    ("it", "mettimi un po' di musica dei Queen", "Queen"),
    ("it", "metti una canzone dei Beatles", "The Beatles"),
    ("it", "metti qualche canzone dei Beatles", "The Beatles"),
    ("it", "metti un disco dei Queen", "Queen"), ("it", "metti il disco dei Queen", "Queen"),
    ("it", "metti l'album dei Queen", "Queen"),
    ("it", "metti qualcosa del Banco del Mutuo Soccorso", "Banco del Mutuo Soccorso"),
    ("en", "play some Pink Floyd", "Pink Floyd"), ("en", "put some Beatles on", "The Beatles"),
    ("en", "can you play a bit of Queen", "Queen"), ("en", "play me some Oasis", "Oasis"),
    ("en", "play some Floyd", "Pink Floyd"),
    ("en", "play a song by the Beatles", "The Beatles"),
    ("en", "play something by the Beatles", "The Beatles"),
    ("en", "play me something by Queen", "Queen"),
    ("en", "play an album by Queen", "Queen"), ("en", "play the album by Queen", "Queen"),
    ("de", "spiel was von Pink Floyd", "Pink Floyd"),
    ("de", "spiel ein bisschen Pink Floyd", "Pink Floyd"),
    ("de", "spiel mir was von den Beatles", "The Beatles"),
    ("de", "spiel ein Lied von den Beatles", "The Beatles"),
    ("de", "spiel Lieder von den Beatles", "The Beatles"),
    ("de", "leg eine Platte von Queen auf", "Queen"),
    ("de", "ich würde gern was von Queen hören", "Queen"),
    ("fr", "mets du Pink Floyd", "Pink Floyd"),
    ("fr", "mets quelque chose de Pink Floyd", "Pink Floyd"),
    ("fr", "mets une chanson des Beatles", "The Beatles"),
    ("fr", "mets un album de Queen", "Queen"), ("fr", "mets l'album de Queen", "Queen"),
    ("es", "pon algo de Pink Floyd", "Pink Floyd"),
    ("es", "pon a los Beatles", "The Beatles"), ("es", "pon a Pink Floyd", "Pink Floyd"),
    ("es", "me gustaría escuchar a los Beatles", "The Beatles"),
    ("es", "pon una canción de los Beatles", "The Beatles"),
    ("es", "pon un disco de Queen", "Queen"),
])
def test_some_of_an_artist_is_their_music(shelf, lang, phrase, artist):
    reply = shelf.router.handle(phrase, lang=lang)
    assert reply.ok, f"«{phrase}»: {reply}"
    assert queue(shelf) == [(r[0], r[1]) for r in SHELF if r[1] == artist]


@pytest.mark.parametrize("lang, phrase, title", [
    ("it", "metti Qualcosa di grande", "Qualcosa di grande"),
    ("it", "metti Qualcosa di grande dei Lunapop", "Qualcosa di grande"),
    ("en", "play Some Might Say", "Some Might Say"),
    ("en", "play Some Might Say by Oasis", "Some Might Say"),
    ("en", "play Something", "Something"),
    ("en", "play Something for Nothing", "Something for Nothing"),
    ("fr", "mets Quelque chose de Tennessee", "Quelque chose de Tennessee"),
    ("fr", "mets Du hast", "Du hast"),
    ("es", "pon Algo de mí", "Algo de mí"), ("es", "pon algo de mi", "Algo de mí"),
    ("es", "pon Algo de mí de Camilo Sesto", "Algo de mí"),
    ("es", "pon A mi manera", "A mi manera"), ("es", "pon A Dios le pido", "A Dios le pido"),
])
def test_a_record_called_that_wins(shelf, lang, phrase, title):
    shelf.router.handle(phrase, lang=lang)
    assert [t for t, _ in queue(shelf)] == [title], phrase


def test_an_album_whose_name_opens_with_the_connector(shelf):
    assert shelf.router.handle("play the album By the Way", lang="en").ok
    assert queue(shelf) == [("By the Way", "Red Hot Chili Peppers")]


@pytest.mark.parametrize("lang, phrase, artist", [
    ("it", "metti una canzone di Zyxwv", "Zyxwv"), ("en", "play a song by Zyxwv", "Zyxwv"),
    ("de", "spiel ein Lied von Zyxwv", "Zyxwv"), ("fr", "mets une chanson de Zyxwv", "Zyxwv"),
    ("es", "pon una canción de Zyxwv", "Zyxwv"),
])
def test_some_of_nobody_is_said_and_nothing_starts(shelf, lang, phrase, artist):
    reply = shelf.router.handle(phrase, lang=lang)
    set_lang(lang)
    assert str(reply) == msg("artist_not_found", artist=artist)
    assert queue(shelf) == []


@pytest.mark.parametrize("lang, phrase", [
    ("it", "metti una canzone"), ("it", "metti un disco"), ("en", "play a song"),
    ("de", "spiel ein Lied"), ("fr", "mets une chanson"), ("es", "pon una canción"),
])
def test_a_song_with_no_name_is_asked_for(shelf, lang, phrase):
    reply = shelf.router.handle(phrase, lang=lang)
    set_lang(lang)
    assert str(reply) == msg("ask_title")
    assert queue(shelf) == []


def test_a_search_that_always_answers_does_not_get_to_pick_the_artist(shelf, monkeypatch):
    """TIDAL's artist search has somebody for any word; «qualcosa di X» plays
    them only when they really are X."""
    monkeypatch.setattr(shelf, "artist_candidates",
                        lambda q, *a, **k: [{"id": "demo://x", "title": "Queen"}])
    reply = shelf.router.handle("metti qualcosa di tranquillante")
    assert not reply.ok and queue(shelf) == []


@pytest.mark.parametrize("lang, phrase", [
    ("en", "some music"), ("it", "un po' di musica"), ("fr", "un peu de musique"),
    ("de", "ein bisschen Musik"), ("es", "un poco de música"),
])
def test_some_music_is_nobody(shelf, monkeypatch, lang, phrase):
    monkeypatch.setattr(shelf, "artist_candidates",
                        lambda q, *a, **k: [{"id": "demo://x", "title": "Roxy Music"}])
    set_lang(lang)
    actions.play_song(shelf, phrase)
    assert queue(shelf) == []


def test_a_blocked_artist_stays_blocked(shelf):
    from actions import Guard
    guard = Guard(restricted=True, blocklist=["queen"])
    for phrase in ("una canzone dei Queen", "un disco dei Queen"):
        assert actions.play_song(shelf, phrase, guard=guard).kind == actions.GATE
    assert actions.play_album(shelf, "dei Queen", guard=guard).kind == actions.GATE
    assert queue(shelf) == []


# -- the same, on the disk -----------------------------------------------------
class Disk:
    """A local library of SHELF: every word asked must be in the name."""

    def __init__(self):
        self.played = []

    def _rows(self, column, query):
        have = lambda s: set(actions._normalize(s).split())  # noqa: E731
        names = dict.fromkeys(r[column] for r in SHELF)
        return [{"id": n, "title": n} for n in names if have(query) <= have(n)]

    def local_track_candidates(self, query):
        return self._rows(0, query)

    def local_artist_candidates(self, query):
        return self._rows(1, query)

    def local_album_candidates(self, query):
        return self._rows(2, query)

    def blocking_service(self, *_):
        return None

    def play_local_artist(self, arg):
        self.played.append(("artist", arg))

    def play_local_track(self, arg):
        self.played.append(("track", arg))


@pytest.mark.parametrize("lang, query, played", [
    ("it", "qualcosa dei Pink Floyd", [("artist", "Pink Floyd")]),
    ("it", "Qualcosa di grande", [("track", "Qualcosa di grande")]),
    ("en", "some Beatles", [("artist", "The Beatles")]),
    ("en", "Some Might Say", [("track", "Some Might Say")]),
    ("es", "a los Beatles", [("artist", "The Beatles")]),
    ("it", "una canzone di Zyxwv", []),
])
def test_the_local_library_reads_it_the_same_way(lang, query, played):
    set_lang(lang)
    disk = Disk()
    reply = actions.play_local(disk, query)
    assert disk.played == played, str(reply)
    assert reply.ok == bool(played)
