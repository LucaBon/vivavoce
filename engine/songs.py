"""One song, out of what the search found.

Which of the results is the record that was asked for, or whether to ask, or
whether to say it is not there — and then starting it, or queueing it, and
finding out who is playing. ``actions.play_song`` does the searching.

Not imported from here: ``actions``, which re-exports this module.
"""

from __future__ import annotations

import difflib
import re
from typing import Dict, Optional

from artists import same_artist
from guard import Guard, is_blocked_item
from matching import (CONFIDENT_SCORE, DIDYOUMEAN_LIMIT, EXACT_SCORE, GATE,
                      ActionResult, _MODE_KEY, _MODE_KEY_BY, _covers,
                      _dedup_by_title_artist, _did_you_mean, _ndistinct_titles,
                      _normalize, _score, _trusts_ranking, near_artist_matches)
from messages import msg
from playback import (STREAM_OFFLINE, after_play, confirm_song, player_offline,
                      player_offline_result, undo_play)

#: How alike the letters of two titles must be for one to be the other misheard,
#: when it is by the artist who was named: «Boemian Rapsodi» 0.87, «Comfortably
#: Nam» 0.90, "Another One" against "Another Brick" 0.64. Letters and not
#: ``_score``, which counts whole words: two slips in two words leave it none.
NEAR_TITLE = 0.8


def _misheard(title: Optional[str], found: Optional[str]) -> bool:
    a, b = (_normalize(re.split(r"\s*[(\[]|\s+-\s+", s or "")[0]).replace(" ", "")
            for s in (title, found))
    return difflib.SequenceMatcher(None, a, b).ratio() >= NEAR_TITLE


def _play_tidal_track(lms, track: Dict, fallback_title: Optional[str], *,
                      mode: str = "play", guard: Optional[Guard] = None,
                      by: Optional[str] = None) -> ActionResult:
    """``by``: the artist the request named, for a feed that did not say whose
    the track is. The player does, and somebody else's is taken back."""
    if guard and guard.blocks_item(track):
        return ActionResult(msg("blocked"), ok=False, kind=GATE)
    # Most feeds hand back a url with the search result. Spotty hands back an
    # item id and keeps the url one level down, so it is fetched here — for the
    # one track actually being played, rather than for all twenty that were
    # searched. Resolved before the guard's second look below, because every
    # branch from here on wants a url.
    url = track.get("url") or (lms.track_url(track["item_id"])
                               if track.get("item_id") else None)
    if not url:
        return ActionResult(msg("no_track_found", title=fallback_title), ok=False)
    if mode == "play":
        lms.play_url(url)
        # Did the audio actually arrive? The same reading carries the artist
        # the search may not have given — see playback.after_play.
        silent, now = after_play(lms)
        if player_offline(now):
            return player_offline_result(lms)
        if silent:
            undo_play(lms)
            return ActionResult(msg("service_not_connected", service=silent),
                                ok=False, kind=STREAM_OFFLINE)
        speech, terms = confirm_song(lms, track, fallback_title, now)
        # confirm_song may have LEARNED the artist from the now-playing
        # status: TIDAL song-search items don't always carry one, and a
        # blocked artist discovered a moment late must still not play — and
        # certainly must not be read aloud in the confirmation.
        if guard and guard.blocks(*terms):
            undo_play(lms)
            return ActionResult(msg("blocked"), ok=False, kind=GATE)
        if by and len(terms) > 1 and not (same_artist(by, terms[1], guests=True)
                                          or near_artist_matches(by, [{"artist": terms[1]}])):
            undo_play(lms)
            return ActionResult(msg("no_track_by", title=fallback_title, artist=by),
                                ok=False)
        return ActionResult(speech, ok=True, terms=terms)
    getattr(lms, f"{mode}_url")(url)
    name = track.get("title") or fallback_title
    artist = track.get("artist")
    if not artist:
        return ActionResult(msg(_MODE_KEY[mode], name=name), ok=True, terms=[name])
    return ActionResult(msg(_MODE_KEY_BY[mode], name=name, artist=artist),
                        ok=True, terms=[name, artist])


def _resolve_song(lms, tracks, title, artist, *, mode: str = "play", guard=None,
                  whole: Optional[str] = None) -> ActionResult:
    """Pick a track, disambiguate, or ask — from the TIDAL results and the parsed
    title/artist. Candidates stay in TIDAL's own relevance order, so padded-junk
    titles ranked low never reach the shortlist. ``whole`` is the unsplit request,
    used to notice that the title/artist split was spurious."""
    # A title that merely CONTAINS a connector splits into a bogus artist:
    # «Cuore di Vetro» parses as 'Cuore' by 'Vetro', «Killed by Death» as
    # 'Killed' by 'Death'. That used to degrade gracefully; with the refusal
    # below it turns into "non ho trovato" while the exact track sits first in
    # the results. If the WHOLE request matches a candidate title, the split
    # was wrong: resolve on the whole request and forget the artist.
    if artist and whole and not _covers(whole, title):
        if any(_covers(whole, t.get("title")) for t in tracks):
            title, artist = whole, None
        elif (not any(_score(title, t.get("title")) >= CONFIDENT_SCORE for t in tracks)
              and any(_score(whole, t.get("title"), subset_floor=False)
                      >= CONFIDENT_SCORE for t in tracks)):
            title, artist = whole, None  # the same, one letter misheard
    exacts = [t for t in tracks if _score(title, t.get("title")) >= EXACT_SCORE]
    strong = [t for t in tracks if _score(title, t.get("title")) >= CONFIDENT_SCORE]
    # 1) An artist was named -> play the matching edition (search_tracks carries the
    #    artist, so this picks the right one among identical-title songs). Every
    #    strong hit is scanned, not just the top 3: the search returns 20, and
    #    the named artist's edition sits below the fold often enough to matter.
    if artist and strong:
        # Their own name before one that only contains it (Queen Latifah).
        best = max(strong, key=lambda t: (same_artist(artist, t.get("artist"), guests=True),
                                          _score(artist, t.get("artist"))))
        if (same_artist(artist, best.get("artist"), guests=True)
                or _score(artist, best.get("artist")) >= CONFIDENT_SCORE):
            return _play_tidal_track(lms, best, title, mode=mode, guard=guard)
        # An artist was named and nobody in the results is them. Say so rather
        # than falling through to exacts[0]: «Yesterday di Vasco Rossi» played
        # The Beatles, and in queue mode it did that without even asking.
        # Only when the results carry artists at all — some feeds don't, and
        # then we genuinely cannot tell.
        if any(t.get("artist") for t in strong):
            # ...but "not sure it is them" and "sure it is not them" are
            # different findings, and this line used to report both as the
            # second: «Comfortably Numb dei Pink Floid» scores 0.66 against
            # Pink Floyd, so one recogniser slip answered "I couldn't find
            # it" with the exact record sitting first in the results.
            # Between the two bars, offer rather than refuse — never play
            # another artist's edition unasked, but do not end the
            # conversation either, and lead with the nearest name so «la 1»
            # is the whole repair. Below the lower bar they really are other
            # people; see NEAR_ARTIST_SCORE for where the gap is.
            near = near_artist_matches(artist, strong)
            if guard and guard.restricted:
                near = [t for t in near
                        if not is_blocked_item(t, guard.blocklist)]
            if near:
                return _did_you_mean(
                    title, _dedup_by_title_artist(near[:DIDYOUMEAN_LIMIT]),
                    key="no_track_by_offer", artist=artist)
            return ActionResult(msg("no_track_by", title=title, artist=artist),
                                ok=False)
    if artist and not strong:
        return _not_that_title(lms, tracks, title, artist, mode=mode, guard=guard)
    # 2) Exact title match -> play TIDAL's top exact (e.g. "Money" over "Money for
    #    Nothing"). 3) No title match at all -> trust TIDAL's own ranking.
    if exacts:
        return _play_tidal_track(lms, exacts[0], title, mode=mode, guard=guard,
                                 by=artist)
    if not strong:
        # Nothing came close to the title. Playing the top result anyway is a
        # bet on the search engine's ranking, and it is only a safe bet where an
        # empty answer is possible: TIDAL and Qobuz return nothing for a query
        # that matches nothing, so results existing at all means something.
        # Spotify always returns something — «zzzzqqqxyzzy» yields fourteen
        # tracks — and there the same line plays a song nobody asked for without
        # saying so. See ServiceSpec.trust_ranking.
        #
        # A bare artist name that ``bare_artist`` could not make a queue of
        # («metti Audioslave», on a feed that says nobody's name) ends here
        # too, and matches no title by design.
        if not _trusts_ranking(lms):
            return ActionResult(msg("no_track_found", title=title), ok=False)
        return _play_tidal_track(lms, tracks[0], title, mode=mode, guard=guard)
    # 4) Several strong partial matches. One song (same title) -> play the top; if
    #    genuinely different titles -> ask the top 3.
    head = strong[:DIDYOUMEAN_LIMIT]
    if guard and guard.restricted:
        head = [t for t in head if not is_blocked_item(t, guard.blocklist)]
    if not head:
        return ActionResult(msg("no_track_found", title=title), ok=False)
    if _ndistinct_titles(head) < 2:
        return _play_tidal_track(lms, head[0], title, mode=mode, guard=guard,
                                 by=artist)
    return _did_you_mean(title, _dedup_by_title_artist(head))


def _not_that_title(lms, tracks, title, artist, *, mode, guard) -> ActionResult:
    """An artist was named and no title in the results is the one asked for.
    The top result used to play, whoever it was by. Now only a record of
    theirs whose title is nearly the one that was said does; the others of
    theirs are offered, and anybody else's is a refusal. A feed that names
    nobody still gets its first result played, and taken back if the player
    says it is somebody else's (``by``)."""
    if guard and guard.restricted:
        tracks = [t for t in tracks if not is_blocked_item(t, guard.blocklist)]
    theirs = [t for t in tracks if same_artist(artist, t.get("artist"), guests=True)]
    near = [t for t in theirs if _misheard(title, t.get("title"))]
    if near and _trusts_ranking(lms):
        return _play_tidal_track(lms, near[0], title, mode=mode, guard=guard)
    if mode == "play" and _trusts_ranking(lms) and not any(
            t.get("artist") for t in tracks) and tracks:
        # Nobody's name on any of them. The player will know whose it is.
        return _play_tidal_track(lms, tracks[0], title, mode=mode, guard=guard,
                                 by=artist)
    offer = near or theirs or near_artist_matches(artist, tracks)
    if offer:
        return _did_you_mean(title, _dedup_by_title_artist(offer),
                             key="no_track_by_offer", artist=artist)
    return ActionResult(msg("no_track_by", title=title, artist=artist), ok=False)
