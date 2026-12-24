"""Voice-action business logic, kept as pure functions for easy testing.

Each function takes an :class:`lms.LMSClient` (or any object with the same
methods) plus already-extracted slot values, performs the LMS/TIDAL operation,
and returns a speech string. The wording lives in the ``messages`` catalog
(referenced by key — see :mod:`messages` for the i18n plan); today the only
catalog is Italian. All LMS failures are turned into a friendly message
instead of raising, so the skill never crashes on a network hiccup.
"""

from __future__ import annotations

from typing import Dict, Optional

from artists import (album_of_artist, bare_artist, play_artist, some_artist,
                     without_its_article)
from guard import Guard, is_blocked_item
from matching import (CONFIDENT_SCORE, GATE, ActionResult, _MODE_SUFFIX, _rank,
                      _resolved_enough, _strip_lead_filler, parse_song_query,
                      unreachable)
from messages import msg
from playback import started
from player.errors import PlayerError
from songs import _play_tidal_track, _resolve_song


def play_song(lms, query: Optional[str], *, mode: str = "play",
              guard: Optional[Guard] = None) -> ActionResult:
    """Resolve and act on a song request. ``mode``: ``"play"`` (replace the
    queue and start it — the default, used by every existing caller),
    ``"add"`` (queue at the end: "aggiungi X alla coda") or ``"insert"``
    (queue right after the current track: "metti X dopo questa")."""
    parsed = parse_song_query(query)
    title, artist, album = parsed["title"], parsed["artist"], parsed["album"]
    if not title and not album:
        return ActionResult(msg("ask_title"), ok=False)
    if guard and guard.blocks(title, artist, album):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    try:
        if album:
            return _play_from_album(lms, title, album, mode=mode, guard=guard)
        # Search on the full text (title + artist) — TIDAL's full-text search wants
        # both — then rank/disambiguate using the parsed parts.
        search_text = " ".join(p for p in (title, artist) if p) or title
        tracks = lms.search_tracks(search_text)
        # «una canzone dei Beatles», "some Pink Floyd"
        some = some_artist(lms, query, title, tracks, mode=mode, guard=guard)
        if some is not None:
            return some
        whole = _strip_lead_filler(query)
        said_song = whole != (query or "").strip()  # «la canzone Queen»
        if not tracks:
            res = None if said_song else without_its_article(lms, whole, mode, guard)
            return res or ActionResult(msg("no_track_found", title=title), ok=False)
        if not said_song:
            res, record = bare_artist(lms, tracks, whole, split=bool(artist),
                                      mode=mode, guard=guard)
            if res is not None:
                return res
            if record is not None:
                return _play_tidal_track(lms, record, title, mode=mode, guard=guard)
        return _resolve_song(lms, tracks, title, artist, mode=mode, guard=guard,
                             whole=whole)
    except PlayerError:
        return unreachable()


def _play_from_album(
    lms, title: Optional[str], album: str, *, mode: str = "play",
    guard: Optional[Guard] = None
) -> ActionResult:
    result = lms.album_tracks(album)
    if not result["album"]:
        return ActionResult(msg("album_not_found", album=album), ok=False)
    if not _resolved_enough(lms, album, result["album"]):
        return ActionResult(msg("album_not_found", album=album), ok=False)
    album_name = result["album"]["title"] or album
    if guard and (guard.blocks_item(result["album"]) or guard.blocks(album_name)):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    suffix = _MODE_SUFFIX[mode]
    if title:
        ranked = _rank(title, result["tracks"])
        if ranked and ranked[0][0] >= CONFIDENT_SCORE:
            track = ranked[0][1]
            if guard and guard.blocks_item(track):
                return ActionResult(msg("blocked"), ok=False, kind=GATE)
            url = track.get("url") or (lms.track_url(track["item_id"])
                                       if track.get("item_id") else None)
            if not url:
                return ActionResult(msg("no_track_found", title=title),
                                    ok=False)
            getattr(lms, f"{mode}_url")(url)
            done = ActionResult(
                msg("playing_track_from_album" + suffix, title=track["title"], album=album_name),
                ok=True, terms=[track["title"], album_name],
            )
            return started(lms, done, guard) if mode == "play" else done
        # title not found in that album -> act on the whole album instead
        getattr(lms, f"{mode}_browse_item")(result["album"]["id"])
        done = ActionResult(
            msg("track_not_in_album" + suffix, title=title, album=album_name),
            ok=True, terms=[title, album_name],
        )
    else:
        getattr(lms, f"{mode}_browse_item")(result["album"]["id"])
        done = ActionResult(msg("playing_album" + suffix, album=album_name),
                            ok=True, terms=[album_name])
    return started(lms, done, guard) if mode == "play" else done


def play_album(lms, album: Optional[str], *, guard: Optional[Guard] = None) -> ActionResult:
    album = (album or "").strip()
    if not album:
        return ActionResult(msg("ask_album"), ok=False)
    if guard and guard.blocks(album):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    try:
        cands = lms.album_candidates(album)
        theirs = album_of_artist(lms, album, cands, guard=guard)
        if theirs is not None:  # «il disco dei Queen»
            return theirs
        if not cands:
            return ActionResult(msg("album_not_found", album=album), ok=False)
        item = _rank(album, cands)[0][1]  # best title match, not blindly the first
        if not _resolved_enough(lms, album, item):
            return ActionResult(msg("album_not_found", album=album), ok=False)
        if guard and guard.blocks_item(item):
            return ActionResult(msg("blocked"), ok=False, kind=GATE)
        lms.play_browse_item(item["id"])
    except PlayerError:
        return unreachable()
    name = item["title"] or album
    return started(lms, ActionResult(msg("playing_album", album=name),
                                     ok=True, terms=[name]), guard)


def play_playlist(lms, name: Optional[str], *, guard: Optional[Guard] = None) -> ActionResult:
    name = (name or "").strip()
    if not name:
        return ActionResult(msg("ask_playlist"), ok=False)
    if guard and guard.blocks(name):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    try:
        cands = lms.playlist_candidates(name)
        if not cands:
            return ActionResult(msg("playlist_not_found", name=name), ok=False)
        item = _rank(name, cands)[0][1]
        if not _resolved_enough(lms, name, item):
            return ActionResult(msg("playlist_not_found", name=name), ok=False)
        if guard and guard.blocks_item(item):
            return ActionResult(msg("blocked"), ok=False, kind=GATE)
        lms.play_browse_item(item["id"])
    except PlayerError:
        return unreachable()
    return started(lms, ActionResult(msg("playing_playlist", name=name),
                                     ok=True, terms=[name]), guard)


# -- favorites & radio (core LMS feature, not a plugin) --------------------
def play_favorites(lms, *, guard: Optional[Guard] = None) -> ActionResult:
    """"riproduci i preferiti": play the first playable saved favorite."""
    try:
        items = lms.favorites_items()
    except PlayerError:
        return unreachable()
    cands = [it for it in items if it.get("id") and it.get("name")]
    if guard and guard.restricted:
        cands = [c for c in cands if not is_blocked_item(c, guard.blocklist)]
    if not cands:
        return ActionResult(msg("favorites_empty"), ok=False)
    chosen = cands[0]
    try:
        lms.favorites_playlist_play(chosen["id"])
    except PlayerError:
        return unreachable()
    return ActionResult(msg("playing_favorites"), ok=True, terms=[chosen["name"]])


def play_radio(lms, name: Optional[str], *, guard: Optional[Guard] = None) -> ActionResult:
    """"metti radio X": search the saved favorites for a station matching X —
    the universal, plugin-agnostic way LMS/Lyrion users save internet-radio
    streams, so this works regardless of which (if any) radio app/plugin the
    server has installed."""
    name = (name or "").strip()
    if not name:
        return ActionResult(msg("ask_radio"), ok=False)
    if guard and guard.blocks(name):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    try:
        items = lms.favorites_items(query=name)
    except PlayerError:
        return unreachable()
    cands = [{"title": it.get("name"), "id": it.get("id")}
             for it in items if it.get("id") and it.get("name")]
    if guard and guard.restricted:
        cands = [c for c in cands if not is_blocked_item(c, guard.blocklist)]
    if not cands:
        return ActionResult(msg("radio_not_found", name=name), ok=False)
    score, best = _rank(name, cands)[0]
    if score < CONFIDENT_SCORE:
        return ActionResult(msg("radio_not_found", name=name), ok=False)
    try:
        lms.favorites_playlist_play(best["id"])
    except PlayerError:
        return unreachable()
    return ActionResult(msg("playing_radio", name=best["title"]), ok=True,
                        terms=[best["title"]])

# -- the rest of the engine, still reachable from here ------------------------
#
# This module was 1054 lines and is now the streaming play family alone: the
# scoring, the blocklist, the transport controls, the numbered list, the local
# library and the after-the-play check live next door. It goes on re-exporting
# every one of their names, and not out of
# politeness — the router, the tools and a great many tests reach for
# ``actions.play_local``, ``actions._score``, ``actions.Guard``, private names
# included, and a split whose whole claim is that nothing behaves differently
# may not open by breaking all of them.
#
# Generated from what those modules actually define. Adding a name over there
# and forgetting it here is the one mistake this file can still make on its
# own, which is why a test walks the other modules and checks.
# ruff: noqa: E402, F401
from matching import (BLOCKLIST, LIST_LIMIT, NEAR_ARTIST_SCORE, _LEAD_FILLER,
                      LOCAL_CONFIDENT, _label, DIDYOUMEAN_LIMIT, EXACT_SCORE,
                      UNREACHABLE, near_artist_matches, _trusts_ranking,
                      _MODE_KEY, _MODE_KEY_BY, _dedup_by_title_artist,
                      _did_you_mean, _ndistinct_titles, _covers, _normalize,
                      _score,
                      _APOSTROPHES, _FOLD_MAP, _ALBUM_SEP, _ARTIST_SEP,
                      _NOT_AN_ARTIST, _fold, _normalize_apart,
                      parse_some, is_called)
from guard import (BLOCKED_SPEECH, NOT_OWNER_SPEECH, parse_blocklist,
                   is_blocked, ITEM_NAME_FIELDS, add_block, remove_block,
                   list_blocks, editing)
from transport import (VOLUME_STEP, pause, resume, next_track, previous_track,
                       change_volume, set_volume, MAX_SLEEP_MINUTES, set_sleep,
                       cancel_sleep, now_playing, clear_queue, queue_list,
                       MAX_SEEK_SECONDS, _span, _seconds, seek_relative,
                       _volume_fixed, _change_sound, refused, mute, unmute)
from everyday import (HELP, _setting, add_favorite, repeat, restart, shuffle,
                      what_to_say)
from artists import (_ARTICLES, _ARTIST_KEY, _GUESTS, ENOUGH_ROWS,
                     LOOKUP_BUDGET, MISHEARD_LENGTH, MISHEARD_NAME,
                     _candidates, _forms, _if_them, _is_quantifier, _mostly,
                     _one_of_each, _play_candidate, _queue, _shelf,
                     _uninflected, is_them, same_artist, without_article,
                     without_band_article)
from playback import (PLAYBACK_SETTLE, PLAYER_OFFLINE, STREAM_OFFLINE, UNREAD,
                      WALKED_AWAY, _walked_away, after_play, confirm_song,
                      player_offline, player_offline_result, undo_play)
from songs import NEAR_TITLE, _misheard, _not_that_title
from candidates import (top_tracks_list, _LOCAL_KIND, _dispatch_play,
                        choose_from, choose_by_name, _is_the_whole_request)
from library import (_LOCAL_KIND_RANK, _local_group, library_candidates,
                     _some_local_artist, _play_local_rows,
                     best_match_score, play_local,
                     play_local_artist,
                     local_albums_list, IMPORT_OFFLINE, _import_offline)
