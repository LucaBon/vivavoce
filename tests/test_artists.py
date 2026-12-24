"""«Metti i Queen»: a bare artist name fills the queue with that artist.

What decides is what the song search already found, so the tests are about two
things at once: who ends up in the queue, and how many questions the catalogue
was asked. A request for a song may not cost one more than it used to.
"""

import contextlib
import os
import sys
from types import SimpleNamespace

import pytest

import actions
from actions import Guard, same_artist
from lms import LMSClient
from messages import msg, set_lang
from player.errors import PlayerError
from router import Router

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "docs", "demo"))
import hifi  # noqa: E402


def row(title, artist=None):
    out = {"url": f"x://{artist}/{title}", "title": title}
    if artist:
        out["artist"] = artist
    return out


def rows(artist, *titles):
    return [row(t, artist) for t in titles]


class Feed(hifi.DemoHifi):
    """A catalogue that answers what it is told, and remembers being asked."""

    def __init__(self, found=(), artists=None, trust=True):
        super().__init__(now=lambda: 1000.0)
        self.found, self.artists = list(found), dict(artists or {})
        self.service = SimpleNamespace(trust_ranking=trust, name="", label="")
        self.asked, self.budgets = [], []
        self.playing_by = "?"

    @contextlib.contextmanager
    def turn_deadline(self, seconds):
        self.budgets.append(seconds)
        yield

    def search_tracks(self, query, count=20):
        self.asked.append(("songs", query))
        found = self.found
        return list(found(query) if callable(found) else found)

    def artist_candidates(self, query, count=20):
        self.asked.append(("artists", query))
        return [{"id": n, "title": n} for n in self.artists]

    def artist_tracks(self, artist, count=20):
        self.asked.append(("tracks of", artist["title"]))
        return self.artists[artist["title"]]

    def _by_url(self, url):
        artist, title = url[4:].split("/", 1)
        if artist == "None":
            artist = self.playing_by
        return {"url": url, "title": title, "artist": artist, "album": "",
                "duration": 200}

    @property
    def queue(self):
        return [(t["artist"], t["title"]) for t in self._queue]

    @property
    def lookups(self):
        return [a for a in self.asked if a[0] != "songs"]


FIVE = ("Bohemian Rhapsody", "Innuendo", "Jealousy", "Mustapha", "One Vision")
QUEEN = rows("Queen", *FIVE)
IMPOSTOR = row("Queen", "Perfume Genius")
OWN_PAGE = rows("Queen", "Page One", "Page Two", "Page Three")


# -- whose name it is ----------------------------------------------------------
@pytest.mark.parametrize("asked, credited", [
    ("Queen", "Queen"), ("i Queen", "Queen"), ("the queen", "Queen"),
    ("les Beatles", "The Beatles"), ("Beatles", "The Beatles"),
    ("Die Ärzte", "Die Ärzte"), ("arzte", "Die Ärzte"),
    ("audio slave", "Audioslave"), ("acdc", "AC/DC"), ("ac dc", "AC/DC"),
    ("sigur ros", "Sigur Rós"), ("l'impératrice", "L'Impératrice"),
    ("Rodríguez", "Los Rodríguez"), ("The The", "The The"),
])
def test_the_same_name_written_otherwise(asked, credited):
    assert same_artist(asked, credited)


@pytest.mark.parametrize("asked, credited", [
    ("Queen", "Queen Latifah"), ("Queen", "Ivy Queen"), ("Queen", "Queens"),
    ("Pink Floyd", "The Australian Pink Floyd Show"),
    ("Pink Floyd", "Pink Floyd Tribute Band"), ("Bach", "Johann Sebastian Bach"),
    ("Prince", "Princess"), ("Muse", "Mouse"), ("Earth", "Earth, Wind & Fire"),
    ("", ""), ("Queen", None), (None, "Queen"), ("the", "The Beatles"),
])
def test_somebody_else(asked, credited):
    assert not same_artist(asked, credited)


@pytest.mark.parametrize("credit", [
    "Queen & David Bowie", "Queen, David Bowie", "Queen feat. Wyclef Jean",
    "Queen ft Wyclef Jean", "Queen; David Bowie", "Queen + Paul Rodgers"])
def test_a_record_with_guests_is_still_theirs(credit):
    assert same_artist("Queen", credit, guests=True)
    assert not same_artist("David Bowie", credit, guests=True)


def test_only_german_takes_a_dative_off():
    assert not same_artist("Ärzten", "Die Ärzte")
    set_lang("de")
    assert same_artist("Ärzten", "Die Ärzte")
    assert not same_artist("Queen", "Quee")


# -- the name decides, on what was already found -------------------------------
def test_a_name_with_records_enough_costs_no_lookup():
    lms = Feed([IMPOSTOR] + QUEEN, {"Queen": OWN_PAGE})
    reply = actions.play_song(lms, "Queen")
    assert str(reply) == "Riproduco la musica di Queen."
    assert lms.queue == [("Queen", t) for t in FIVE]
    assert lms.asked == [("songs", "Queen")]


def test_fewer_records_ask_for_the_artists_own_page():
    lms = Feed([IMPOSTOR] + QUEEN[:4], {"Queen": OWN_PAGE})
    assert actions.play_song(lms, "i Queen").terms == ["Queen"]
    assert lms.queue == [("Queen", t["title"]) for t in OWN_PAGE]
    assert lms.lookups == [("artists", "Queen"), ("tracks of", "Queen")]
    assert lms.budgets == [actions.LOOKUP_BUDGET]


def test_editions_of_one_title_are_not_a_queue():
    killers = rows("Queen", *(f"Killer Queen ({y} Remaster)" for y in range(6)))
    lms = Feed(killers, {"Queen": OWN_PAGE})
    actions.play_song(lms, "Queen")
    assert lms.queue == [("Queen", t["title"]) for t in OWN_PAGE]


def test_a_tie_goes_to_the_song():
    lms = Feed([IMPOSTOR, QUEEN[0]], {"Queen": OWN_PAGE})
    actions.play_song(lms, "Queen")
    assert lms.queue == [("Perfume Genius", "Queen")]
    assert lms.lookups == []


@pytest.mark.parametrize("query", ["la canzone Queen", "il brano Queen"])
def test_saying_song_means_the_song(query):
    lms = Feed([IMPOSTOR] + QUEEN, {"Queen": OWN_PAGE})
    actions.play_song(lms, query)
    assert lms.queue == [("Perfume Genius", "Queen")]
    assert lms.lookups == []


def test_the_song_of_the_band_of_the_same_name():
    found = rows("Talk Talk", "Talk Talk", "It's My Life", "Such a Shame")
    lms = Feed(found, {"Talk Talk": found})
    actions.play_song(lms, "Talk Talk dei Talk Talk")
    assert lms.queue == [("Talk Talk", "Talk Talk")]
    actions.play_song(lms, "Talk Talk")
    assert len(lms.queue) == 3


@pytest.mark.parametrize("lang, name", [
    ("it", "Banco del Mutuo Soccorso"), ("en", "Death by Stereo")])
def test_a_name_with_a_connector_in_it_is_whole(lang, name):
    set_lang(lang)
    lms = Feed(rows(name, *FIVE))
    assert actions.play_song(lms, name).terms == [name]
    assert len(lms.queue) == 5


def test_a_tribute_band_is_not_the_band():
    lms = Feed(rows("The Australian Pink Floyd Show", "Time", "Money")
               + rows("Pink Floyd", *FIVE))
    actions.play_song(lms, "Pink Floyd")
    assert {a for a, _ in lms.queue} == {"Pink Floyd"}


def test_a_band_that_opens_like_another_is_not_spoken_for_it():
    found = rows("Earth, Wind & Fire", *FIVE)
    lms = Feed(found + [row("Old Black", "Earth")], {"Earth": OWN_PAGE})
    assert actions.play_song(lms, "Earth").terms == ["Earth"]


# -- part of a name, or a name misheard ----------------------------------------
def test_part_of_a_name_when_most_results_are_theirs():
    lms = Feed(rows("Lucio Battisti", *FIVE) + [row("Altro", "Mogol")])
    assert str(actions.play_song(lms, "Battisti")) == \
        "Riproduco la musica di Lucio Battisti."


def test_a_misheard_name_is_said_as_the_catalogue_writes_it():
    lms = Feed(rows("Pink Floyd", *FIVE))
    assert str(actions.play_song(lms, "Pink Floid")) == \
        "Riproduco la musica di Pink Floyd."


def test_a_search_that_always_answers_is_not_trusted_with_a_misheard_name():
    lms = Feed(rows("Pink Floyd", *FIVE), trust=False)
    reply = actions.play_song(lms, "Pink Floid")
    assert not reply.ok and lms.queue == []


def test_a_name_one_letter_away_needs_most_of_the_results():
    lms = Feed(rows("Mouse", "A", "B") + rows("X", "C") + rows("Y", "D"))
    reply = actions.play_song(lms, "Muse")
    assert "la musica di" not in str(reply)
    assert lms.lookups == []


# -- a feed that does not say whose its songs are ------------------------------
BLIND = [row("Like a Stone"), row("Cochise")]


def test_a_feed_with_no_names_is_asked_once():
    lms = Feed(BLIND, {"Audioslave Tribute": [], "Audioslave": OWN_PAGE})
    assert actions.play_song(lms, "audio slave").terms == ["Audioslave"]
    assert len(lms.queue) == 3


def test_and_with_nobody_of_that_name_it_plays_what_it_did():
    lms = Feed(BLIND, {"Somebody Else": OWN_PAGE})
    lms.playing_by = "Audioslave"
    assert str(actions.play_song(lms, "Audioslave")) == \
        "Riproduco Like a Stone di Audioslave."
    assert lms.lookups == [("artists", "Audioslave")]


# -- the lookup is an improvement, never a failure -----------------------------
def _refuses(self, *a, **k):
    raise PlayerError("no")


@pytest.mark.parametrize("name, answer", [
    ("artist_candidates", _refuses), ("artist_tracks", _refuses),
    ("artist_candidates", lambda self, *a, **k: []),
    ("artist_tracks", lambda self, *a, **k: [])])
def test_a_lookup_that_fails_leaves_what_was_found(monkeypatch, name, answer):
    monkeypatch.setattr(Feed, name, answer)
    lms = Feed([IMPOSTOR] + QUEEN[:3], {"Queen": OWN_PAGE})
    assert str(actions.play_song(lms, "Queen")) == "Riproduco la musica di Queen."
    assert lms.queue == [("Queen", t) for t in FIVE[:3]]


def test_one_record_is_announced_as_one(monkeypatch):
    monkeypatch.setattr(Feed, "artist_candidates", _refuses)
    lms = Feed([row("Other", "Somebody")] + QUEEN[:1], trust=False)
    assert str(actions.play_song(lms, "Queen")) == \
        "Riproduco Bohemian Rhapsody di Queen."


def test_a_slow_lookup_does_not_open_the_breaker(transport, make_tidal, monkeypatch):
    """The lookup's timeout is the lookup's, not evidence that the server is off."""
    import player.resilience as resilience
    clock = SimpleNamespace(t=0.0)
    monkeypatch.setattr(resilience.time, "monotonic", lambda: clock.t)
    lms = LMSClient("http://lms.local:9000", "aa:bb", transport=transport)
    feed = make_tidal(categories={"Songs": "S", "Artists": "A"}, items={"S": [
        {"isaudio": 1, "url": f"tidal://{n}.flc", "name": t, "artist": "Queen"}
        for n, t in enumerate(FIVE[:2])]})

    def slow(cmd):
        if "item_id:A" in cmd:
            clock.t += 5
            raise lms.unreachable("timed out")
        return feed(cmd)

    transport.responses["tidal"] = slow
    for _ in range(4):
        assert actions.play_song(lms, "Queen").ok
    assert lms._breaker.open_for() == 0


# -- what a song costs ---------------------------------------------------------
@pytest.mark.parametrize("query, found", [
    ("Time", rows("Pink Floyd", "Time", "Money") + rows("Hans Zimmer", "Time")),
    ("Time dei Pink Floyd", rows("Pink Floyd", "Time")),
    ("La Bamba", rows("Ritchie Valens", "La Bamba")),
    ("Cuore di Vetro", rows("Matia Bazar", "Cuore di Vetro")),
    ("Bohemian Rapsodi", QUEEN[:1]),
    ("Time", [row("Time")]),
    ("titolo inesistente", []), ("La prossima volta", []), ("Il cielo", []),
])
def test_a_song_costs_one_search_as_it_always_did(query, found):
    lms = Feed(found, {"Queen": OWN_PAGE})
    actions.play_song(lms, query)
    assert len(lms.asked) == 1 and lms.budgets == []


def test_a_miss_that_opens_like_a_band_costs_one_lookup_more():
    lms = Feed([], {"Queen Latifah": OWN_PAGE})
    assert not actions.play_song(lms, "i Queen").ok
    assert lms.asked == [("songs", "i Queen"), ("artists", "Queen")]
    lms = Feed([], {"Queen": OWN_PAGE})
    assert actions.play_song(lms, "i Queen").terms == ["Queen"]


# -- a name was said, and no title fits ----------------------------------------
def test_somebody_elses_record_is_refused():
    lms = Feed(rows("Queen", "Innuendo") + rows("ABBA", "Waterloo"))
    reply = actions.play_song(lms, "Xyzzy di Vasco Rossi")
    assert str(reply) == msg("no_track_by", title="Xyzzy", artist="Vasco Rossi")
    assert not reply.ok and lms.queue == []


def test_another_record_of_theirs_is_offered():
    lms = Feed([row("Waterloo", "ABBA")] + QUEEN)
    reply = actions.play_song(lms, "Xyzzy dei Queen")
    assert reply.kind == "disambiguate" and lms.queue == []
    assert {c["artist"] for c in reply.candidates} == {"Queen"}


def test_their_record_misheard_plays():
    lms = Feed([row("Waterloo", "ABBA")] + QUEEN[1:] + QUEEN[:1])
    actions.play_song(lms, "Boemian Rapsodi dei Queen")
    assert lms.queue == [("Queen", "Bohemian Rhapsody")]


def test_a_misheard_title_with_a_connector_is_not_an_artist():
    lms = Feed(rows("Matia Bazar", "Cuori di Vetro"))
    actions.play_song(lms, "Cuore di Vetro")
    assert lms.queue == [("Matia Bazar", "Cuori di Vetro")]


def test_with_no_names_in_the_feed_nothing_is_bet():
    lms = Feed(BLIND)
    lms.playing_by = "Audioslave"           # the player says whose it was
    assert not actions.play_song(lms, "Xyzzy dei Queen").ok
    assert lms.queue == []
    # Nothing plays yet in a queue, so there is nobody to ask.
    assert not actions.play_song(lms, "Xyzzy dei Queen", mode="add").ok
    assert lms.queue == []


def test_the_player_finds_out_it_is_somebody_else():
    lms = Feed([row("Yesterday")])
    lms.playing_by = "The Beatles"
    reply = actions.play_song(lms, "Yesterday di Vasco Rossi")
    assert str(reply) == msg("no_track_by", title="Yesterday", artist="Vasco Rossi")
    assert lms.queue == []
    lms.playing_by = "Vasco Rossi"
    assert actions.play_song(lms, "Yesterday di Vasco Rossi").ok


def test_the_name_itself_before_one_that_contains_it():
    lms = Feed([row("Sorridi", "Queen Latifah"), row("Sorridi", "Queen")])
    actions.play_song(lms, "Sorridi dei Queen")
    assert lms.queue == [("Queen", "Sorridi")]


# -- some of them, when they are not there -------------------------------------
LATIFAH = {"Queen Latifah": rows("Queen Latifah", "U.N.I.T.Y.")}


@pytest.mark.parametrize("ask", [
    lambda lms: actions.play_song(lms, "qualcosa dei Queen"),
    lambda lms: actions.play_song(lms, "qualcosa dei Queen", mode="add"),
    lambda lms: actions.album_of_artist(lms, "dei Queen", []) or
    actions.ActionResult("", ok=False),
])
def test_queen_latifah_is_not_queen(ask):
    lms = Feed([IMPOSTOR, row("Dancing Queen", "ABBA")], LATIFAH)
    assert not ask(lms).ok
    assert lms.queue == []


def test_bach_is_johann_sebastian():
    lms = Feed([row("Aria", "Glenn Gould")], {"Johann Sebastian Bach": OWN_PAGE})
    assert str(actions.play_song(lms, "qualcosa di Bach")) == \
        "Riproduco la musica di Johann Sebastian Bach."


def test_a_first_name_takes_the_songs_to_settle():
    lms = Feed(rows("Vasco Rossi", *FIVE), {"Vasco Rossi": OWN_PAGE})
    assert actions.play_song(lms, "qualcosa di Vasco").terms == ["Vasco Rossi"]


def test_an_artist_who_is_there_costs_no_second_search():
    lms = Feed([], {"Queen Latifah": [], "Queen": OWN_PAGE})
    assert actions.play_song(lms, "qualcosa dei Queen").ok
    assert [a for a in lms.asked if a[0] == "songs"] == [("songs", "qualcosa Queen")]


def test_songs_by_somebody_say_who_was_found():
    lms = Feed([], LATIFAH)
    assert str(actions.play_artist(lms, "Queen")) == \
        "Riproduco la musica di Queen Latifah."


def test_von_den_aerzten(monkeypatch):
    monkeypatch.setattr(hifi, "CATALOGUE", (
        ("Westerland", "Die Ärzte", "Album", 221), ("Junge", "Die Ärzte", "Album", 187)))
    lms = hifi.DemoHifi(now=lambda: 1000.0)
    router = Router(lms, default_service=None, services=())
    for said in ("spiel was von den Ärzten", "spiel Lieder von den Ärzten"):
        lms.clear_queue()
        reply = router.handle(said, lang="de")
        assert reply.terms == ["Die Ärzte"], said
        assert len(lms._queue) == 2


# -- kid-safe ------------------------------------------------------------------
def guard(*terms):
    return Guard(restricted=True, blocklist=list(terms))


@pytest.mark.parametrize("query, found, blocked", [
    ("Pink Floid", rows("Pink Floyd", *FIVE), "pink floyd"),   # misheard
    ("Battisti", rows("Lucio Battisti", *FIVE), "lucio battisti"),
    ("Queen", QUEEN, "queen"),
])
def test_the_name_that_was_found_is_checked(query, found, blocked):
    lms = Feed(found)
    reply = actions.play_song(lms, query, guard=guard(blocked))
    assert reply.kind == actions.GATE and lms.queue == []


@pytest.mark.parametrize("mode", ["play", "add", "insert"])
def test_a_blocked_record_is_left_out_of_the_queue(mode):
    for lms in (Feed(QUEEN), Feed(QUEEN[:2], {"Queen": QUEEN})):
        assert actions.play_song(lms, "Queen", mode=mode, guard=guard("mustapha")).ok
        assert ("Queen", "Mustapha") not in lms.queue and len(lms.queue) == 4


def test_every_record_blocked_is_a_refusal():
    lms = Feed(QUEEN)
    assert actions.play_song(lms, "Queen", guard=guard(*FIVE)).kind == actions.GATE
    assert lms.queue == []


def test_a_blocked_name_learned_from_the_player():
    lms = Feed(BLIND, {"Audioslave": BLIND})
    lms.playing_by = "Chris Cornell"
    reply = actions.play_song(lms, "Audioslave", guard=guard("chris cornell"))
    assert reply.kind == actions.GATE and lms.queue == []


def test_the_next_alternative_does_not_get_round_the_refusal(monkeypatch):
    lms = Feed(rows("Pink Floyd", *FIVE))
    router = Router(lms, default_service=None, services=())
    monkeypatch.setattr(actions, "play_song", lambda lms, q, _real=actions.play_song,
                        **k: _real(lms, q, guard=guard("pink floyd")))
    out = router.handle_many(["metti Pink Floid", "metti Queen"], None, "it")
    assert not out["ok"] and lms.queue == []
    assert ("songs", "Queen") not in lms.asked


# -- the queue: at the end, and right after this one ---------------------------
@pytest.mark.parametrize("query", ["Queen", "qualcosa dei Queen", "i Queen"])
def test_an_artist_is_queued_in_order(query):
    lms = Feed(QUEEN, {"Queen": QUEEN})
    lms.play_tracks(rows("ABBA", "Waterloo", "Fernando"))
    reply = actions.play_song(lms, query, mode="insert")
    assert str(reply) == "Metto la musica di Queen subito dopo questa."
    assert [t for _, t in lms.queue] == ["Waterloo", *FIVE, "Fernando"]
    lms.play_tracks(rows("ABBA", "Waterloo", "Fernando"))
    reply = actions.play_song(lms, query, mode="add")
    assert str(reply) == "Ho aggiunto la musica di Queen alla coda."
    assert [t for _, t in lms.queue] == ["Waterloo", "Fernando", *FIVE]


def test_the_lms_is_sent_them_in_the_order_that_makes_that_order(lms, transport):
    three = [{"url": f"tidal://{n}.flc", "queue_title": "t"} for n in (1, 2, 3)]
    lms.play_tracks(three, mode="add")
    assert transport.commands() == [
        ["playlist", "add", f"tidal://{n}.flc", "t"] for n in (1, 2, 3)]
    transport.calls.clear()
    lms.play_tracks(three, mode="insert")   # each lands right after the current
    assert transport.commands() == [
        ["playlist", "insert", f"tidal://{n}.flc"] for n in (3, 2, 1)]


@pytest.mark.parametrize("mode, option", [
    ("play", "replace"), ("add", "add"), ("insert", "next")])
def test_music_assistant_is_sent_them_in_one_call(ma, ma_transport, mode, option):
    ma_transport.responses["music/search"] = {"tracks": [
        {"uri": f"tidal://track/{n}", "name": t, "artists": [{"name": "Queen"}]}
        for n, t in enumerate(FIVE)]}
    ma_transport.responses["player_queues/get"] = {
        "state": "playing", "current_item": {"name": "x"}}
    assert actions.play_song(ma, "i Queen", mode=mode).ok
    sent = [a for c, a in ma_transport.calls if c == "player_queues/play_media"]
    assert [(a["option"], a["media"]) for a in sent] == [
        (option, [f"tidal://track/{n}" for n in range(5)])]
    assert ma_transport.commands().count("music/search") == 1


# -- on the disk ---------------------------------------------------------------
class Disk:
    def __init__(self, *artists):
        self.artists, self.done, self.asked = artists, [], []

    def local_artist_candidates(self, query):
        self.asked.append(query)
        words = set(actions._normalize(query).split())
        return [{"id": a, "title": a} for a in self.artists
                if words <= set(actions._normalize(a).split())]

    def local_track_candidates(self, query):
        return []

    local_album_candidates = local_track_candidates

    def blocking_service(self, *_):
        return None

    def play_local_artist(self, arg):
        self.done.append(("play", arg))

    def add_local_artist(self, arg):
        self.done.append(("add", arg))


@pytest.mark.parametrize("query, mode, artists, done", [
    ("i Queen", "play", ["Queen"], [("play", "Queen")]),
    ("les Beatles", "play", ["The Beatles"], [("play", "The Beatles")]),
    ("i Queen", "add", ["Queen"], [("add", "Queen")]),
    ("i Queen", "play", ["Queen Latifah"], []),
    ("qualcosa dei Queen", "add", ["Queen"], [("add", "Queen")]),
    ("qualcosa dei Queen", "play", ["Queen", "Queen Latifah"], [("play", "Queen")]),
    ("qualcosa dei Queen", "play", ["Queen Latifah"], []),
    ("qualcosa di Bach", "play", ["Johann Sebastian Bach"],
     [("play", "Johann Sebastian Bach")]),
])
def test_the_library_reads_the_name_the_same_way(query, mode, artists, done):
    set_lang("fr" if query.startswith("les") else "it")
    disk = Disk(*artists)
    reply = actions.play_local(disk, query, mode=mode)
    assert disk.done == done and reply.ok == bool(done)


def test_a_miss_on_the_disk_asks_again_only_past_an_article():
    disk = Disk("Queen")
    actions.play_local(disk, "Zyxwv")
    assert disk.asked == ["Zyxwv"]


# -- said out loud, in five languages ------------------------------------------
@pytest.mark.parametrize("lang, phrase, artist", [
    ("it", "metti i Pink Floyd", "Pink Floyd"),
    ("it", "vorrei ascoltare i Queen", "Queen"),
    ("it", "metti Queen", "Queen"),
    ("en", "play Queen", "Queen"), ("en", "play the Beatles", "The Beatles"),
    ("de", "ich würde gern Queen hören", "Queen"),
    ("de", "spiel die Beatles", "The Beatles"),
    ("fr", "mets les Beatles", "The Beatles"), ("fr", "mets Queen", "Queen"),
    ("es", "pon a Queen", "Queen"), ("es", "pon Queen", "Queen"),
])
def test_a_name_fills_the_queue(monkeypatch, lang, phrase, artist):
    shelf = tuple((t, a, "Album", 200) for a in ("Pink Floyd", "Queen", "The Beatles")
                  for t in FIVE) + (("Queen", "Perfume Genius", "Too Bright", 230),)
    monkeypatch.setattr(hifi, "CATALOGUE", shelf)
    lms = hifi.DemoHifi(now=lambda: 1000.0)
    reply = Router(lms, default_service=None, services=()).handle(phrase, lang=lang)
    set_lang(lang)
    assert str(reply) == msg("playing_artist", artist=artist)
    assert [t["artist"] for t in lms._queue] == [artist] * 5


@pytest.mark.parametrize("lang, phrase, key", [
    ("it", "aggiungi qualcosa dei Queen alla coda", "queued_artist"),
    ("it", "aggiungi i Queen alla coda", "queued_artist"),
    ("en", "add Queen to the queue", "queued_artist"),
    ("de", "füge Queen zur Warteschlange hinzu", "queued_artist"),
    ("fr", "ajoute Queen à la file d'attente", "queued_artist"),
    ("es", "añade Queen a la cola", "queued_artist"),
    ("it", "metti i Queen dopo questa", "queued_next_artist"),
    ("en", "play Queen next", "queued_next_artist"),
])
def test_a_name_joins_the_queue(lang, phrase, key):
    lms = Feed(QUEEN, {"Queen": QUEEN})
    lms.play_tracks(rows("ABBA", "Waterloo"))
    reply = Router(lms, default_service=None, services=()).handle(phrase, lang=lang)
    set_lang(lang)
    assert str(reply) == msg(key, artist="Queen")
    assert len(lms.queue) == 6 and lms.queue[0] == ("ABBA", "Waterloo")


def test_a_service_that_plays_nothing_passes_the_artist_on(lms, transport, make_feed):
    def feed(service):
        return make_feed(categories={"Songs": "S"}, items={"S": [
            {"isaudio": 1, "url": f"{service}://{n}.flac", "name": t, "artist": "Queen"}
            for n, t in enumerate(FIVE)]})
    transport.responses["tidal"] = feed("tidal")
    transport.responses["qobuz"] = feed("qobuz")

    def status(_cmd):
        started = [c for c in transport.commands() if c[:2] == ["playlist", "play"]]
        dead = started and started[-1][2].startswith("tidal")
        return {"mode": "stop" if dead else "play", "playlist_cur_index": "0",
                "time": 0 if dead else 3,
                "playlist_loop": [{"title": FIVE[0], "artist": "Queen"}]}
    transport.responses["status"] = status
    router = Router(lms, default_service="tidal", services=("tidal", "qobuz"))
    reply = router.handle("metti i Queen", source="tidal")
    assert str(reply) == "Riproduco la musica di Queen da Qobuz."


def test_the_library_first_when_no_source_was_named(lms, transport):
    transport.responses["artists"] = lambda cmd: {"artists_loop": (
        [{"id": 9, "artist": "Queen"}] if "search:Queen" in cmd else [])}
    reply = Router(lms).handle("metti i Queen", source="auto")
    assert str(reply) == "Riproduco Queen dalla tua musica."
    assert ["playlistcontrol", "cmd:load", "artist_id:9"] in transport.commands()


def test_a_name_in_a_room_fills_that_rooms_queue(lms, transport, make_feed):
    from test_multiroom_sleep import make_multiroom
    transport.responses["tidal"] = make_feed(categories={"Songs": "S"}, items={"S": [
        {"isaudio": 1, "url": f"tidal://{n}.flc", "name": t, "artist": "Queen"}
        for n, t in enumerate(FIVE)]})
    router = Router(lms, multiroom=make_multiroom(pro=True))
    reply = router.handle("metti i Queen in cucina", source="tidal")
    assert str(reply) == "Riproduco la musica di Queen da TIDAL in Cucina."
    assert ("bb:bb", ["playlist", "add", "tidal://4.flc"]) in transport.calls


def test_what_a_turn_has_no_time_to_insert_still_lands_in_order(lms, transport):
    three = [{"url": f"tidal://{n}.flc"} for n in (1, 2, 3)]
    with lms.turn_deadline(3):      # less than what a turn keeps for its end
        lms.play_tracks(three, mode="insert")
    for thread in list(lms._tails.threads):
        thread.join(5)
    assert transport.commands() == [
        ["playlist", "insert", f"tidal://{n}.flc"] for n in (3, 2, 1)]
