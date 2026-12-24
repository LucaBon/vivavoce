"""A request for an artist's music rather than for a title.

``play_artist`` answers the one that says so («canzoni dei Queen»).
``some_artist`` and ``album_of_artist`` answer the ones that only look like a
title or an album: «una canzone dei Beatles», "some Pink Floyd", «pon a Queen»,
«il disco dei Queen». Every one of them can also BE a title — «Qualcosa di
grande», "Some Might Say", «A mi manera», the album "By the Way" — so the
record is looked for first, and wins.

Not imported from here: ``actions``, which re-exports this module.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from connectors import for_lang
from guard import Guard
from matching import (GATE, NEAR_ARTIST_SCORE, ActionResult, _rank,
                      _resolved_enough, _score, is_called, parse_some,
                      unreachable)
from messages import get_lang, msg
from playback import started
from player.errors import PlayerError

#: How close a catalogue's artist must be to the name asked for, before a
#: sentence that could have meant something else plays them. A search that is
#: trusted for «canzoni di X» is not enough here: asked for "mí" it answers
#: with somebody.
SOME_ARTIST_SCORE = NEAR_ARTIST_SCORE


def is_them(who: Optional[str], name: Optional[str]) -> bool:
    """Whether ``name`` is the artist ``who`` asks for. Without the subset
    floor: «grande dei Lunapop» contains "Lunapop" and is not them."""
    return _score(who, name, subset_floor=False) >= SOME_ARTIST_SCORE


def play_artist(lms, artist: Optional[str], *, guard: Optional[Guard] = None) -> ActionResult:
    artist = (artist or "").strip()
    if not artist:
        return ActionResult(msg("ask_artist"), ok=False)
    if guard and guard.blocks(artist):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    try:
        cands = lms.artist_candidates(artist)
        if not cands:
            return ActionResult(msg("artist_not_found", artist=artist), ok=False)
        # Best name match, not blindly the first — the same shape play_album
        # and play_playlist already use. The search is an ARTIST search, so its
        # top row is usually right; "usually" is what put a lullaby label ahead
        # of the band one layer down, and this costs nothing.
        item = _rank(artist, cands)[0][1]
        if not _resolved_enough(lms, artist, item):
            return ActionResult(msg("artist_not_found", artist=artist), ok=False)
        if guard and guard.blocks_item(item):
            return ActionResult(msg("blocked"), ok=False, kind=GATE)
        tracks = lms.artist_tracks(item)
        if not tracks:
            return ActionResult(msg("artist_unplayable", artist=artist), ok=False)
        if guard and guard.restricted:
            tracks = [t for t in tracks if not guard.blocks_item(t)]
            if not tracks:
                return ActionResult(msg("blocked"), ok=False, kind=GATE)
        lms.play_tracks(tracks)
    except PlayerError:
        return unreachable()
    return started(lms, ActionResult(msg("playing_artist", artist=artist),
                                     ok=True, terms=[artist]), guard)


def _if_them(lms, who: str, guard: Optional[Guard]) -> Optional[ActionResult]:
    """``who``'s music, or None when the catalogue has nobody of that name."""
    cands = lms.artist_candidates(who)
    if not cands or not is_them(who, _rank(who, cands)[0][1].get("title")):
        return None
    return play_artist(lms, who, guard=guard)


def some_artist(lms, query: Optional[str], title: Optional[str],
                tracks: List[Dict], *,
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
    res = _if_them(lms, who, guard)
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
    return _if_them(lms, m.group(1).strip(), guard)
