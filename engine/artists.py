"""A request for an artist's music rather than for a title.

``play_artist`` answers the one that says so («canzoni dei Queen»).
``some_artist`` and ``album_of_artist`` answer the ones that only look like a
title or an album: «una canzone dei Beatles», "some Pink Floyd", «pon a Queen»,
«il disco dei Queen». ``bare_artist`` answers the one that says nothing at all:
«metti i Queen». Every one of them can also BE a title — «Qualcosa di grande»,
"Some Might Say", «A mi manera», the album "By the Way", Perfume Genius's song
*Queen* — so what the search found is looked at first.

Whose name a catalogue has written is :func:`same_artist`'s question, not
``matching._score``'s: that one gives "The Australian Pink Floyd Show" 0.95 for
«Pink Floyd» and "AC/DC" 0.36 for «acdc».

Not imported from here: ``actions``, which re-exports this module.
"""

from __future__ import annotations

import difflib
import re
from collections import Counter
from typing import Dict, List, Optional, Set, Tuple

from connectors import for_lang
from guard import Guard
from matching import (CONFIDENT_SCORE, GATE, ActionResult, _covers,
                      _normalize, _normalize_apart, _rank, _resolved_enough,
                      _score, _trusts_ranking, is_called, parse_some,
                      unreachable)
from messages import get_lang, msg
from playback import started
from player.errors import PlayerError

#: Leading articles a band name is said with or without. One set for every
#: language, unlike the connectors: the name is in the band's language, not in
#: the speaker's («metti i Beatles», «mets les Pink Floyd», «spiel Die Ärzte»).
_ARTICLES = frozenset("i gli le il lo la l the der die das los las el les".split())

#: Where a credit stops being the artist and starts being their guests.
_GUESTS = re.compile(r"\s*(?:[,;&+]|\b(?:feat|ft|featuring)\b).*$", re.IGNORECASE)

#: How alike two names must be, spaces aside, to be one name misheard: «pink
#: floid» 0.89, «daft pank» 0.88, «metalica» 0.94. "Muse"/"Mouse" (0.89) and
#: "Prince"/"Princess" (0.86) are above it too, which is why it is never
#: enough alone: short names are out, and most of the results must be theirs.
MISHEARD_NAME = 0.85
MISHEARD_LENGTH = 5

#: Different records by an artist that a song search has to have found for them
#: to be a queue as they stand, without asking for the artist.
ENOUGH_ROWS = 5

#: Seconds the artist lookup behind a bare name may take. It is an improvement
#: on an answer already in hand, so it does not get the whole turn.
LOOKUP_BUDGET = 3.0


# -- whose name it is ----------------------------------------------------------
def without_article(name: Optional[str]) -> str:
    """``name`` without a leading article: «i Queen» -> "Queen"."""
    m = re.match(r"\s*(\w+)(?:\s+|['\u2019]\s*)(?=\S)", name or "")
    if m and _normalize(m.group(1)) in _ARTICLES:
        return name[m.end():].strip()
    return (name or "").strip()


def _uninflected(name: Optional[str]) -> str:
    """``name`` without the ending its sentence gave it: «von den Ärzten»."""
    name = (name or "").strip()
    bare = for_lang(get_lang()).case_ending.sub("", name)
    return bare if len(bare) >= MISHEARD_LENGTH else name


def _forms(name: Optional[str]) -> Set[str]:
    """The spellings under which ``name`` is the same name: spaces and
    punctuation gone, with and without its article."""
    out = set()
    for words in (_normalize(name).split(), _normalize_apart(name).split()):
        out.add("".join(words))
        if len(words) > 1 and words[0] in _ARTICLES:
            out.add("".join(words[1:]))
    return out - {""}


def same_artist(asked: Optional[str], credited: Optional[str], *,
                guests: bool = False) -> bool:
    """Whether ``credited``, as a catalogue writes it, is who was ``asked``
    for. ``guests``: "Queen & David Bowie" is Queen too — for a record that is
    wanted, not for finding out who somebody is ("Earth, Wind & Fire")."""
    want = _forms(asked) | _forms(_uninflected(asked))
    return bool(want & _forms(credited)) or bool(
        guests and want & _forms(_GUESTS.sub("", credited or "")))


def _mostly(lms, rows: List[Dict], who: str) -> Optional[str]:
    """The artist more than half of ``rows`` are by, when ``who`` is part of
    their name («Battisti») or their name misheard («Pink Floid»)."""
    counted = Counter(r["artist"] for r in rows if r.get("artist"))
    if not counted:
        return None
    name, n = counted.most_common(1)[0]
    if n * 2 <= len(rows):
        return None
    if _covers(without_article(who), name):
        return name
    # A search that always answers has a majority for any noise.
    if not _trusts_ranking(lms):
        return None
    a, b = (_normalize(without_article(s)).replace(" ", "") for s in (who, name))
    alike = (min(len(a), len(b)) >= MISHEARD_LENGTH and
             difflib.SequenceMatcher(None, a, b).ratio() >= MISHEARD_NAME)
    return name if alike else None


def is_them(who: Optional[str], name: Optional[str]) -> bool:
    """Whether ``name`` is the artist ``who`` asks for, on the names alone:
    the same name, or the end of it — «Bach» is Johann Sebastian Bach, and
    «Queen» is not Queen Latifah."""
    if same_artist(who, name):
        return True
    asked, theirs = _normalize(who).split(), _normalize(name).split()
    return bool(asked) and theirs[-len(asked):] == asked


def _candidates(lms, who: str) -> List[Dict]:
    """The catalogue's artists for ``who`` — for «Ärzten», if it has nobody
    of that name, for «Ärzte»."""
    cands = lms.artist_candidates(who)
    if not cands and _uninflected(who) != who:
        cands = lms.artist_candidates(_uninflected(who))
    return cands or []


# -- their music ---------------------------------------------------------------
_ARTIST_KEY = {"play": "playing_artist", "add": "queued_artist",
               "insert": "queued_next_artist"}


def _queue(lms, name: str, tracks: List[Dict], mode: str,
           guard: Optional[Guard]) -> ActionResult:
    """Put ``tracks``, all by ``name``, on the player. ``name`` is the
    catalogue's: said out loud, it is how a wrong artist gets noticed."""
    if guard and guard.blocks(name):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    if guard and guard.restricted:
        tracks = [t for t in tracks if not guard.blocks_item(t)]
        if not tracks:
            return ActionResult(msg("blocked"), ok=False, kind=GATE)
    done = ActionResult(msg(_ARTIST_KEY[mode], artist=name), ok=True, terms=[name])
    if mode != "play":
        lms.play_tracks(tracks, mode=mode)
        return done
    lms.play_tracks(tracks)
    return started(lms, done, guard)


def _play_candidate(lms, item: Dict, asked: str, mode: str,
                    guard: Optional[Guard]) -> ActionResult:
    """Everything the catalogue has under the artist row ``item``."""
    name = item.get("title") or asked
    if guard and (guard.blocks(name) or guard.blocks_item(item)):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    tracks = lms.artist_tracks(item)
    if not tracks:
        return ActionResult(msg("artist_unplayable", artist=asked), ok=False)
    return _queue(lms, name, tracks, mode, guard)


def play_artist(lms, artist: Optional[str], *, guard: Optional[Guard] = None) -> ActionResult:
    artist = (artist or "").strip()
    if not artist:
        return ActionResult(msg("ask_artist"), ok=False)
    if guard and guard.blocks(artist):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    try:
        cands = _candidates(lms, artist)
        if not cands:
            return ActionResult(msg("artist_not_found", artist=artist), ok=False)
        # The artist of that name, or the best name match — not blindly the
        # first, the same shape play_album and play_playlist already use. The
        # search is an ARTIST search, so its top row is usually right;
        # "usually" is what put a lullaby label ahead of the band one layer
        # down, and this costs nothing.
        item = next((c for c in cands if same_artist(artist, c.get("title"))), None)
        if item is None:
            item = _rank(artist, cands)[0][1]
            if not _resolved_enough(lms, artist, item):
                return ActionResult(msg("artist_not_found", artist=artist), ok=False)
        return _play_candidate(lms, item, artist, "play", guard)
    except PlayerError:
        return unreachable()


def _if_them(lms, who: str, mode: str,
             guard: Optional[Guard]) -> Optional[ActionResult]:
    """``who``'s music, or None when the catalogue has nobody of that name.

    The artist search answers "Queen Latifah" for «Queen» when it has no
    Queen. So with nobody of that very name, the songs found for it decide who
    is meant: one more call, never spent on an artist who is there."""
    cands = _candidates(lms, who)
    item = next((c for c in cands if same_artist(who, c.get("title"))), None)
    if item is None and cands:
        rows = lms.search_tracks(who) or []
        name = _mostly(lms, rows, who)
        if name:
            item = next((c for c in cands if same_artist(name, c.get("title"))), None)
        elif not any(same_artist(who, r.get("artist"), guests=True) for r in rows):
            item = next((c for c in cands if is_them(who, c.get("title"))), None)
    return _play_candidate(lms, item, who, mode, guard) if item else None


# -- a name and nothing else ---------------------------------------------------
def bare_artist(lms, tracks: List[Dict], whole: str, *, split: bool,
                mode: str = "play",
                guard: Optional[Guard] = None
                ) -> Tuple[Optional[ActionResult], Optional[Dict]]:
    """``(answer, record)`` for «metti i Queen»: the answer, or the one record
    by them there is to play. Neither when ``whole`` is not the name of an
    artist, and the song path goes on with it.

    ``tracks`` is what the song search found, and it is what decides: nothing
    is asked of the catalogue until the request is known to be a name, so a
    request for a song costs what it always did. ``split`` is whether
    ``whole`` also reads as "title by artist"; the exact name is tried first
    even then (Banco del Mutuo Soccorso, Death by Stereo).
    """
    named = [t for t in tracks if same_artist(whole, t.get("artist"))]
    theirs = [t for t in tracks if named
              and same_artist(whole, t.get("artist"), guests=True)]
    rivals = [t for t in tracks if t not in theirs and _covers(whole, t.get("title"))]
    if named and len(theirs) > len(rivals):
        name = Counter(t["artist"] for t in named).most_common(1)[0][0]
        return _shelf(lms, name, theirs, whole, mode, guard), theirs[0]
    if split or any(_score(whole, t.get("title")) >= CONFIDENT_SCORE for t in tracks):
        return None, None
    name = _mostly(lms, tracks, whole)
    if name:
        theirs = [t for t in tracks if same_artist(name, t.get("artist"), guests=True)]
        return _shelf(lms, name, theirs, whole, mode, guard), theirs[0]
    if any(t.get("artist") for t in tracks):
        return None, None
    # A feed that does not say who its songs are by. No title fits, so the
    # song path would be betting on the first row: ask for the name once.
    return _shelf(lms, whole, [], whole, mode, guard), None


def without_band_article(whole: str) -> str:
    """«i Queen» -> "Queen", and "The Beatles" and «La Bamba» as they are."""
    return for_lang(get_lang()).band_article.sub("", whole)


def without_its_article(lms, whole: str, mode: str,
                        guard: Optional[Guard]) -> Optional[ActionResult]:
    """The answer to «metti i Queen» when the song search found nothing for
    it: a strict catalogue has no «i» to match. One lookup, and only for a
    request that opens like a band's name and has already missed."""
    bare = without_band_article(whole)
    return _shelf(lms, bare, [], bare, mode, guard) if bare != whole else None


def _shelf(lms, name: str, rows: List[Dict], whole: str, mode: str,
           guard: Optional[Guard]) -> Optional[ActionResult]:
    """``name``'s music: ``rows``, what the song search already found by them,
    when that is a queue; their own page of the catalogue when it is not, and
    ``rows`` after all when that cannot be had. None when that leaves less
    than two records: one is a song, and is announced as one."""
    if guard and guard.blocks(name):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    rows = _one_of_each(rows)
    # Titles with the name in them are why the search found them: «Queen»
    # answers with six Killer Queens.
    told = [t for t in rows if not _covers(without_article(whole), t.get("title"))]
    if len(told) < ENOUGH_ROWS:
        try:
            with lms.turn_deadline(LOOKUP_BUDGET):
                item = next((c for c in lms.artist_candidates(name)
                             if same_artist(name, c.get("title"))), None)
                found = lms.artist_tracks(item) if item else None
        except PlayerError:
            item = found = None
        if item and guard and guard.blocks_item(item):
            return ActionResult(msg("blocked"), ok=False, kind=GATE)
        if found:
            return _queue(lms, item.get("title") or name, found, mode, guard)
    return _queue(lms, name, rows, mode, guard) if len(rows) > 1 else None


def _one_of_each(rows: List[Dict]) -> List[Dict]:
    """``rows`` with one edition of each title, the first."""
    seen, out = set(), []
    for t in rows:
        title = _normalize(re.split(r"\s*[(\[]|\s+-\s+", t.get("title") or "")[0]
                           or t.get("title"))
        if title not in seen:
            seen.add(title)
            out.append(t)
    return out


# -- some of them --------------------------------------------------------------
def some_artist(lms, query: Optional[str], title: Optional[str],
                tracks: List[Dict], *, mode: str = "play",
                guard: Optional[Guard] = None) -> Optional[ActionResult]:
    """The answer to «una canzone dei Beatles», or None when ``query`` is a
    title after all and the song path goes on with it.

    ``title`` and ``tracks`` are what ``play_song`` already has: the title the
    request splits into («Qualcosa di grande» dei Lunapop) and what the search
    found, so telling the two readings apart costs no extra call.
    """
    some = parse_some(query)
    if some is None:
        return None
    who, said = some
    if not who:
        return ActionResult(msg("ask_title"), ok=False)
    # «Something» by the Beatles is a record, "something by the Beatles" is
    # not a request for it: the quantifier on its own is no title.
    bare = _is_quantifier(title)
    names = (query,) if bare else (query, title)
    if any(is_called(name, t.get("title"))
           for t in tracks or () for name in names):
        return None
    res = _if_them(lms, who, mode, guard)
    if res is not None:
        return res
    # Nobody by that name. «Una canzone di Xyz» can only have meant them, so
    # it is said; with a title of its own in it, or no connector, it may still
    # be a song, and the song path decides as it always has.
    if said and bare:
        return ActionResult(msg("artist_not_found", artist=who), ok=False)
    return None


def _is_quantifier(title: Optional[str]) -> bool:
    """Whether all that is left in front of the artist is «una canzone»."""
    return bool(for_lang(get_lang()).some_alone.match((title or "").strip()))


def album_of_artist(lms, album: str, cands: List[Dict], *,
                    guard: Optional[Guard] = None) -> Optional[ActionResult]:
    """The answer to «il disco dei Queen», which names no album: their music.
    None when an album has that name, or nobody has the other."""
    m = for_lang(get_lang()).of.match(album)
    if not m or any(is_called(album, c.get("title")) for c in cands or ()):
        return None
    return _if_them(lms, m.group(1).strip(), "play", guard)
