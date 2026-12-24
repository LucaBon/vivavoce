"""The everyday sentences the router used to get wrong, in five languages.

One table per kind of command, and every row says what has to reach the
player — the command, not the pattern that matched — because each of these
bugs was a sentence that matched *something*: a skip where thirty seconds were
asked for, a pause where a timer was, a song where a skip was.

Beside each table, the neighbours that must not move: a fix for «metti la
prossima canzone» that stole «metti La prossima volta» would be the same bug
turned round.
"""

import pytest

from messages import msg, set_lang
from parsing import clean_command
from router import Router

NEXT, PREV = ["playlist", "index", "+1"], ["playlist", "index", "-1"]
PAUSE, UP, DOWN = ["pause", "1"], ["mixer", "volume", "+5"], ["mixer", "volume", "-5"]
CONTROLS = ("pause", "mixer", "sleep", "time")


def volume(level):
    return ["mixer", "volume", str(level)]


def controls(transport):
    """Every command that touched the player, and none that only read."""
    return [c for c in transport.commands()
            if c[0] in CONTROLS or c[:2] == ["playlist", "index"]]


def searched(transport):
    return [part[len("search:"):] for c in transport.commands() for part in c
            if str(part).startswith("search:")]


@pytest.fixture
def router(lms, transport, make_tidal):
    """TIDAL with every kind of search and nothing in it: what was looked for
    is the evidence, and nothing starts."""
    transport.responses["tidal"] = make_tidal(
        categories={"Songs": "S", "Albums": "AL", "Artists": "AR", "Playlists": "P"})
    transport.responses["status"] = {
        "mode": "play", "time": 100, "mixer volume": 40,
        "playlist_loop": [{"title": "Cap. 1", "artist": "PF", "duration": 9000}]}
    return Router(lms)


# -- what each sentence must do to the player ----------------------------------
COMMANDS = [
    # 1. the next track, behind a play verb
    ("it", "metti la prossima canzone", NEXT),
    ("it", "metti la canzone successiva", NEXT),
    ("it", "metti la canzone precedente", PREV),
    ("en", "play the next song", NEXT),
    ("en", "play next", NEXT),
    ("en", "play the previous track", PREV),
    ("fr", "mets la chanson suivante", NEXT),
    ("fr", "mets le prochain morceau", NEXT),
    ("fr", "mets la chanson précédente", PREV),
    ("es", "pon la siguiente canción", NEXT),
    ("es", "pon la próxima", NEXT),
    ("es", "pon la anterior", PREV),
    ("de", "spiel das nächste Lied", NEXT),
    ("de", "mach das nächste Lied auf", NEXT),
    ("de", "spiel den vorherigen Titel", PREV),
    # 2. stopping
    ("it", "smetti di suonare", PAUSE),
    ("it", "smetti la musica", PAUSE),
    ("it", "smettila", PAUSE),
    ("it", "basta", PAUSE),
    ("it", "basta con la musica", PAUSE),
    ("it", "spegni", PAUSE),
    ("it", "spegni la musica", PAUSE),
    ("it", "interrompi la musica", PAUSE),
    # 5. a delay is a timer, however it is said
    ("it", "stop tra un quarto d'ora", ["sleep", "900"]),
    ("it", "ferma tra tre quarti d'ora", ["sleep", "2700"]),
    ("it", "ferma la musica tra una mezz'ora", ["sleep", "1800"]),
    ("it", "spegni tra quarantacinque minuti", ["sleep", "2700"]),
    ("it", "smetti tra ventuno minuti", ["sleep", "1260"]),
    ("en", "stop in a quarter of an hour", ["sleep", "900"]),
    ("en", "stop in 30 seconds", ["sleep", "30"]),
    ("en", "stop in forty-five minutes", ["sleep", "2700"]),
    ("en", "stop in forty five minutes", ["sleep", "2700"]),
    ("de", "stopp in einer Viertelstunde", ["sleep", "900"]),
    ("de", "schalt in fünfundvierzig Minuten aus", ["sleep", "2700"]),
    ("fr", "arrête dans un quart d'heure", ["sleep", "900"]),
    ("fr", "arrête dans quarante-cinq minutes", ["sleep", "2700"]),
    ("es", "apaga en un cuarto de hora", ["sleep", "900"]),
    ("es", "apaga en cincuenta y cinco minutos", ["sleep", "3300"]),
    # ...and with the delay said first
    ("it", "tra 30 minuti ferma la musica", ["sleep", "1800"]),
    ("it", "tra un'ora e mezza spegni", ["sleep", "5400"]),
    ("it", "fra un quarto d'ora metti in pausa", ["sleep", "900"]),
    ("en", "in 30 minutes stop the music", ["sleep", "1800"]),
    ("en", "in half an hour, turn the music off", ["sleep", "1800"]),
    ("de", "in 30 Minuten stopp die Musik", ["sleep", "1800"]),
    ("de", "in einer Stunde mach die Musik aus", ["sleep", "3600"]),
    ("fr", "dans 30 minutes arrête la musique", ["sleep", "1800"]),
    ("fr", "dans une demi-heure mets la musique en pause", ["sleep", "1800"]),
    ("es", "en 30 minutos para la música", ["sleep", "1800"]),
    ("es", "dentro de una hora apaga la música", ["sleep", "3600"]),
    # 6. the volume, by number and by «la musica»
    ("it", "metti il volume a 30", volume(30)),
    ("it", "alza il volume a 30", volume(30)),
    ("it", "volume al trenta per cento", volume(30)),
    ("it", "abbassa il volume a zero", volume(0)),
    ("en", "set the volume to 30", volume(30)),
    ("en", "turn the volume down to twenty-five", volume(25)),
    ("en", "volume 30", volume(30)),
    ("de", "Lautstärke auf 30", volume(30)),
    ("de", "stell die Lautstärke auf dreißig Prozent", volume(30)),
    ("fr", "mets le volume à 30", volume(30)),
    ("fr", "monte le son à quarante", volume(40)),
    ("es", "pon el volumen a 30", volume(30)),
    ("es", "sube el volumen al treinta y cinco", volume(35)),
    ("it", "abbassa la musica", DOWN),
    ("it", "alza la musica", UP),
    ("en", "turn the music down", DOWN),
    ("en", "turn up the music", UP),
]


@pytest.mark.parametrize("lang, phrase, command", COMMANDS)
def test_the_command_that_reaches_the_player(router, transport, lang, phrase, command):
    reply = router.handle(phrase, lang=lang)
    assert reply.ok, f"«{phrase}»: {reply}"
    assert controls(transport) == [command], f"«{phrase}»: {reply}"
    assert searched(transport) == []


# 4. a jump in time is never a jump of track (100 s into the track)
@pytest.mark.parametrize("lang, phrase, target", [
    ("it", "vai avanti di 1 minuto e 30 secondi", 190),
    ("it", "vai avanti di 1 minuto e 30", 190),
    ("it", "vai avanti di un'ora", 3700),
    ("it", "avanti veloce di 30 secondi", 130),
    ("it", "vai avanti di un'ora e mezza", 5500),
    ("it", "vai avanti di un quarto d'ora", 1000),
    ("it", "vai avanti di 30 secondi, grazie", 130),
    ("en", "go forward 1 minute and 30 seconds", 190),
    ("en", "go forward an hour", 3700),
    ("en", "go forward 30 seconds, please", 130),
    ("fr", "avance d'une minute et 30 secondes", 190),
    ("fr", "avance d'une heure", 3700),
    ("de", "spul 1 Minute und 30 Sekunden zurück", 10),
    ("de", "spul eine Viertelstunde vor", 1000),
    ("es", "adelanta 1 minuto y 30 segundos", 190),
    ("es", "adelanta una hora", 3700),
])
def test_a_jump_in_time_stays_in_the_track(router, transport, lang, phrase, target):
    reply = router.handle(phrase, lang=lang)
    assert controls(transport) == [["time", str(target)]], f"«{phrase}»: {reply}"


@pytest.mark.parametrize("lang, phrase", [
    ("it", "vai avanti di un bel po' di minuti"),
    ("it", "torna indietro al minuto 3"),
    ("en", "go forward to minute 12"),
    ("de", "spul zur Minute 12 zurück"),
    ("fr", "avance de je ne sais combien de minutes"),
    ("es", "adelanta hasta el minuto 12"),
])
def test_a_direction_and_a_unit_nobody_could_read_is_asked(router, transport, lang, phrase):
    reply = router.handle(phrase, lang=lang)
    set_lang(lang)
    assert str(reply) == msg("ask_seek"), f"«{phrase}»: {reply}"
    assert transport.commands() == []


# 3. a question about the music, asked with a play verb
@pytest.mark.parametrize("lang, phrase", [
    ("it", "cosa suona adesso"), ("it", "chi suona questa canzone"),
    ("it", "che canzone suona"), ("it", "chi suona"),
    ("en", "who plays this song"), ("en", "who's playing"),
    ("de", "wer spielt das Lied"), ("fr", "qui joue cette chanson"),
    ("es", "quién toca esta canción"),
])
def test_who_is_playing_is_a_question(router, transport, lang, phrase):
    reply = router.handle(phrase, lang=lang)
    set_lang(lang)
    assert str(reply) == msg("now_playing_by", title="Cap. 1", artist="PF")
    assert searched(transport) == []


# 2, second half: a request that says not to
@pytest.mark.parametrize("lang, phrase", [
    ("en", "don't play Time"), ("en", "don't stop the music"),
    ("en", "please don't stop the music"), ("en", "do not play my favourites"),
    ("en", "replay this song"),
    ("it", "non voglio ascoltare Time"),
    ("de", "mach die Musik nicht aus"),
])
def test_a_negated_command_does_nothing(router, transport, lang, phrase):
    reply = router.handle(phrase, lang=lang)
    assert not reply.ok
    assert transport.commands() == [], f"«{phrase}»: {reply}"


# 7, 8, 11 and the courtesy: what is looked for
SEARCHES = [
    ("it", "mettimi Time", "Time"),
    ("it", "mettimi Don't Stop Me Now", "Don't Stop Me Now"),
    ("it", "voglio sentire Time", "Time"),
    ("it", "fammi sentire Time", "Time"),
    ("it", "vorrei ascoltare Time", "Time"),
    ("it", "fammi sentire l'album Animals", "Animals"),
    ("it", "voglio sentire le canzoni dei Queen", "Queen"),
    ("it", "metti Alza il volume", "Alza il volume"),
    ("it", "metti Time grazie", "Time"),
    ("it", "metti l'album Animals per favore", "Animals"),
    ("en", "play Pump Up the Volume", "Pump Up the Volume"),
    ("en", "play The 1975", "The 1975"),
    ("en", "play Time, thank you", "Time"),
    ("en", "play the album Animals please", "Animals"),
    ("de", "spiel Erhöhe die Lautstärke", "Erhöhe die Lautstärke"),
    ("de", "spiel das Album Animals bitte", "Animals"),
    # in front, behind the verb, and before the source
    ("it", "per favore metti Time", "Time"),
    ("it", "metti per favore Time", "Time"),
    ("it", "metti Time per favore dalla mia musica", "Time"),
    ("en", "please, play Time", "Time"),
    ("en", "play Time please from my music", "Time"),
    ("de", "spiel bitte Time", "Time"),
    ("fr", "mets s'il te plaît Time", "Time"),
    ("es", "pon por favor Time", "Time"),
]


@pytest.mark.parametrize("lang, phrase, wanted", SEARCHES)
def test_what_is_looked_for(router, transport, lang, phrase, wanted):
    router.handle(phrase, lang=lang)
    assert controls(transport) == []
    assert searched(transport) and set(searched(transport)) == {wanted}


# -- the neighbours, which were right and stay right ---------------------------
@pytest.mark.parametrize("lang, phrase, wanted", [
    ("it", "metti La prossima volta", "La prossima volta"),
    ("it", "metti Volume 4", "Volume 4"),
    ("it", "metti Grazie", "Grazie"),
    ("it", "metti Mille grazie", "Mille grazie"),
    ("it", "metti Say Please", "Say Please"),
    ("it", "metti Basta così", "Basta così"),
    ("en", "play Thank You", "Thank You"),
    ("en", "play I Thank You", "I Thank You"),
    ("en", "play Pretty Please", "Pretty Please"),
    ("en", "play Please, Please, Please", "Please, Please, Please"),
    ("en", "play the album Please", "Please"),
    ("en", "play Next to Me", "Next to Me"),
    ("en", "play Don't Stop the Music", "Don't Stop the Music"),
    ("en", "play Volume 4", "Volume 4"),
    ("de", "spiel Nicht allein", "Nicht allein"),
    ("fr", "mets Pas toi", "Pas toi"),
    ("fr", "mets Merci", "Merci"),
    ("en", "play Please Mr Postman", "Please Mr Postman"),
    ("de", "spiel Bitte bitte", "Bitte bitte"),
    ("es", "pon Gracias a la vida", "Gracias a la vida"),
])
def test_a_title_that_looks_like_a_command_is_still_a_title(
        router, transport, lang, phrase, wanted):
    router.handle(phrase, lang=lang)
    assert controls(transport) == []
    assert searched(transport) and set(searched(transport)) == {wanted}


@pytest.mark.parametrize("lang, phrase, command", [
    ("it", "vai avanti ora", NEXT),
    ("it", "mettimi la prossima", NEXT),
    ("it", "vai avanti al secondo brano", NEXT),
    ("en", "go back to the second song", PREV),
    ("en", "put the volume up", UP),
    ("it", "alza il volume", UP),
    ("it", "ferma tra poco", PAUSE),
    ("it", "ferma in cucina", PAUSE),
    ("it", "tra poco ferma la musica", PAUSE),
    ("en", "in the kitchen stop the music", PAUSE),
    ("en", "stop in the second room", PAUSE),
])
def test_a_command_that_always_worked_still_does(router, transport, lang, phrase, command):
    router.handle(phrase, lang=lang)
    assert controls(transport) == [command]


def test_turning_the_light_off_is_not_about_the_music(router, transport):
    assert not router.handle("spegni la luce").ok
    assert transport.commands() == []


@pytest.mark.parametrize("phrase", ["metti il volume a 300", "volume a 101"])
def test_a_volume_past_the_end_is_refused(router, transport, phrase):
    reply = router.handle(phrase)
    assert str(reply) == msg("volume_range") and not reply.ok
    assert transport.commands() == []


def test_the_volume_by_number_on_music_assistant(ma, ma_transport):
    assert Router(ma, services=()).handle("volume a 30").ok
    assert ma_transport.args_for("players/cmd/volume_set") == {
        "player_id": "ma-player-1", "volume_level": 30}


@pytest.mark.parametrize("lang, phrase", [
    ("it", "tra due ore e un quarto ferma la musica"),
    ("en", "in 30 minutes don't stop the music"),
])
def test_a_delay_said_first_and_half_read_does_not_pause(router, transport, lang, phrase):
    router.handle(phrase, lang=lang)
    assert controls(transport) == []


def test_a_timer_in_seconds_says_seconds(router):
    assert str(router.handle("stop in 30 seconds", lang="en")) == (
        "Okay, stopping in 30 seconds.")


# -- lists: «quali album ho dei …», and picking from one -------------------------
@pytest.mark.parametrize("phrase, artist", [
    ("quali album ho dei Pink Floyd", "Pink Floyd"),
    ("quali album ho degli ABBA", "ABBA"),
    ("quali album ho della PFM", "PFM"),
    ("quali album ho del Banco", "Banco"),
    ("quali album ho dell'Orchestra Casadei", "Orchestra Casadei"),
])
def test_albums_by_a_band_with_an_article(router, transport, phrase, artist):
    router.handle(phrase)
    assert searched(transport) and set(searched(transport)) == {artist}


def test_top_tracks_by_a_band_with_an_article(router, transport):
    router.handle("quali sono i brani più ascoltati dei Queen")
    assert set(searched(transport)) == {"Queen"}


@pytest.fixture
def listing(router, transport):
    """A list of two songs, read out and waiting for a choice."""
    router.candidates = [{"title": "Time", "url": "tidal://1.flc"},
                         {"title": "Money", "url": "tidal://2.flc"}]
    router._open_list("tidal")
    return router


SECOND = ["playlist", "play", "tidal://2.flc"]


@pytest.mark.parametrize("lang, phrase", [
    ("it", "metti 2"), ("it", "mettimi 2"), ("it", "metti due"),
    ("it", "la 2 per favore"), ("it", "la seconda grazie"),
    ("it", "metti la seconda grazie"), ("it", "la 2ª"),
    ("en", "play 2"), ("en", "the 2nd one"), ("en", "play the second one thanks"),
    ("de", "spiel 2"), ("de", "die zweite, danke"),
    ("fr", "mets 2"), ("fr", "la 2ème"), ("fr", "la 2e"),
    ("es", "pon 2"), ("es", "la 2ª"),
])
def test_a_pick_from_the_open_list(listing, transport, lang, phrase):
    reply = listing.handle(phrase, lang=lang)
    assert reply.ok, f"«{phrase}»: {reply}"
    assert SECOND in transport.commands()
    assert searched(transport) == []


@pytest.mark.parametrize("phrase, wanted", [("play 22", "22"),
                                            ("play The 1975", "The 1975")])
def test_a_number_no_list_has_is_a_title(listing, transport, phrase, wanted):
    listing.handle(phrase, lang="en")
    assert set(searched(transport)) == {wanted}


def test_a_negated_title_can_still_be_picked_by_name(listing, transport):
    listing.candidates[1]["title"] = "Don't Stop Me Now"
    assert listing.handle("don't stop me now", lang="en").ok
    assert SECOND in transport.commands()
    assert PAUSE not in transport.commands()


# -- 10. yes and no, with the comma a recogniser or a keyboard puts in ----------
@pytest.mark.parametrize("lang, phrase, yes", [
    ("it", "sì, grazie", True), ("it", "sì, per favore", True),
    ("it", "no, grazie", False),
    ("en", "yes, please", True), ("en", "no, thank you", False),
    ("de", "ja, bitte", True), ("de", "nein, danke", False),
    ("fr", "oui, merci", True), ("fr", "non, merci", False),
    ("es", "sí, gracias", True), ("es", "no, gracias", False),
])
def test_an_answer_with_a_comma(router, transport, lang, phrase, yes):
    import actions
    ran = []
    router._offer("?", lambda: ran.append(1) or actions.ActionResult("ok", ok=True))
    assert router.handle(phrase, lang=lang).ok
    assert ran == ([1] if yes else [])
    assert router.offer is None


# -- the courtesy, on its own --------------------------------------------------
@pytest.mark.parametrize("lang, said, left", [
    ("it", "Metti la 2, per favore.", "Metti la 2"),
    ("it", "metti Time per favore, grazie", "metti Time"),
    ("it", "grazie", "grazie"),
    ("it", "blocca Grazie", "blocca Grazie"),
    ("en", "block Thank You", "block Thank You"),
    ("en", "yes thank you", "yes"),
    ("fr", "mets Time s'il te plaît", "mets Time"),
    ("it", "Per favore, vai avanti di 30 secondi", "vai avanti di 30 secondi"),
    ("it", "blocca Mille grazie", "blocca Mille grazie"),
    ("it", "Grazie Roma", "Grazie Roma"),
    ("en", "please number 2, thanks", "number 2"),
    ("en", "Please Please Me", "Please Please Me"),
    ("en", "please", "please"),
    ("de", "bitte die 2", "die 2"),
    ("fr", "s'il vous plaît, la 2", "la 2"),
    ("es", "por favor otra", "otra"),
    ("es", "Gracias a la vida", "Gracias a la vida"),
    (None, "metti Time per favore", "metti Time per favore"),
])
def test_clean_command_takes_the_courtesy_off(lang, said, left):
    assert clean_command(said, lang) == left


def test_no_pattern_steps_over_a_closing_courtesy_of_its_own():
    """The words live in each pack's COURTESY and come off in one place; a
    pattern that spells its thanks again is the copy that will disagree."""
    import re

    from lang import PACKS
    word = re.compile(r"grazie|thanks|danke|piacere\b|cortesia")
    for code, pack in PACKS.items():
        for key, pattern in pack.PATTERNS.items():
            text = getattr(pattern, "pattern", pattern)
            assert not word.search(text), (code, key)
        assert not any(word.search(t) or "favor" in t for t in pack.DURATION_TAIL)


def test_a_long_courteous_ramble_is_not_slow():
    import time
    start = time.monotonic()
    clean_command("grazie " * 140 + "x", "it")
    clean_command("mille , " * 120 + "grazie", "it")
    assert time.monotonic() - start < 1.0
