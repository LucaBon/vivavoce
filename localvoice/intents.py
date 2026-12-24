"""The intent table: one spoken phrase in, one action out.

Split out on its own because the size ratchet in ``tests/test_packaging.py``
said exactly this («the intent table has outgrown its module»). It is the part
that grows every time the product learns something new to understand, so it now
grows alone instead of dragging the dispatch flow, the conversation state and
the number parsing over the line with it.

The numbered steps are an order, not a list: earlier ones win, that ordering is
load-bearing in several places, and each of those places says so where it sits.

A mixin over :class:`router.Router`, for the reason given in
``conversation.py``: the routing reads and writes the router\'s own state.
"""

from __future__ import annotations

import re

import actions
import moods
from conversation import MOOD_TTL
from messages import msg
from parsing import _as_number, _service_re, repair_play_verb

# «the N» past this is a name, not a position: "play The 1975". A read-out is
# five rows long, so there is room to answer "choose between 1 and 5".
MAX_SPOKEN_PICK = 20


class IntentTable:
    """Every phrase the router knows how to act on."""

    def _route(self, t: str, source: str, P: dict, *,
               repaired: bool = False) -> str:
        # 0) kid-safe voice management (Pro; list/edit gated on the PIN unlock).
        if self.kidsafe:
            m = (P["block_add"].match(t) or P["block_remove"].match(t)
                 or P["block_list"].match(t))
            if m:
                if not self.kidsafe.pro_ok():
                    return actions.ActionResult(msg("pro_required"), ok=False,
                                                kind=actions.GATE)
                is_owner = self.kidsafe.is_unlocked(self.client_id)
                if P["block_add"].match(t):
                    return actions.add_block(
                        self.kidsafe.store,
                        P["block_add"].match(t).group(1).strip(),
                        is_owner=is_owner)
                if P["block_remove"].match(t):
                    return actions.remove_block(
                        self.kidsafe.store,
                        P["block_remove"].match(t).group(1).strip(),
                        is_owner=is_owner)
                return actions.list_blocks(self.kidsafe.store, is_owner=is_owner)

        # 0a) a request that says NOT to: "don't play Time" played it, "don't
        # stop the music" stopped it. Ahead of everything that looks for a
        # verb, because every step below finds the one being negated. Nothing
        # is done and the reply says it was not understood — but the row of an
        # open list may be called "Don't Stop Me Now", and saying it picks it.
        if P["negated"].match(t):
            chosen = self._pick_by_name(t, P)
            if chosen is not None:
                return chosen
            self._unmatched = True
            return actions.ActionResult(msg("router_fallback"), ok=False)

        # 0a') shuffle, repeat, mute, start over, favourites, help — see
        # intents_everyday.py.
        res = self._route_everyday(t, P)
        if res is not None:
            return res

        # 0b) queue management (song-level: "aggiungi X alla coda" / "add X to
        # the queue", "metti X dopo questa" / "play X next", clear/list) and
        # favorites/radio. Checked here, ahead of `is_play` and the transport
        # block below, on purpose: "aggiungi"/"add ... to the queue" aren't
        # play verbs, so `is_play` would stay False for them and let a title
        # containing a bare transport word ("aggiungi Stop alla coda") get
        # mistaken for actions.pause() before ever reaching these patterns —
        # each one here is anchored on its own distinctive marker phrase
        # ("alla coda"/"to the queue", "dopo questa"/"next", ...), so moving
        # them first can't itself swallow a genuine transport command. The UI
        # source selector decides where a queued song comes from, exactly
        # like a plain play request (step 8) — explicit "da tidal .../from my
        # music ..." overrides aren't supported for queue commands (out of
        # scope; those phrases still work for a plain play request).
        if P["queue_clear"].search(t):
            return actions.clear_queue(self.lms)
        if P["queue_list"].search(t):
            return actions.queue_list(self.lms, guard=self._guard)
        m = P["queue_add"].search(t)
        if m:
            return self._resolve_queue(m.group(1).strip(), "add", source)
        m = P["queue_insert"].search(t)
        if m:
            return self._resolve_queue(m.group(1).strip(), "insert", source)
        # Favorites & radio — LMS core feature, source-independent (not a
        # streaming service, so the source selector doesn't apply).
        if P["favorites"].search(t):
            # «unless it cannot, do it» — see ConversationState._unable.
            return (self._unable("favorites", say="no_favorites")
                    or actions.play_favorites(self.lms, guard=self._guard))
        m = P["radio"].search(t)
        if m:
            return actions.play_radio(self.lms, m.group(1).strip(), guard=self._guard)

        # 0c) vague requests — «metti qualcosa di rilassante», «music for
        # dinner» (engine/moods.py). Sitting above the play verbs, and above
        # the transport block below, is only safe because three things have to
        # hold at once, and the third was the one this step originally missed:
        # the phrase has to START as a request to play (the pattern is anchored
        # — see lang/it.py, where the list of phrases that used to start the
        # music while asking to stop it is written out), a marker noun a title
        # never carries has to follow immediately, and what that captures has
        # to BE a whole mood word. «metti la musica di Vasco Rossi» clears the
        # first two and fails the third, and goes on to the artist path
        # exactly as before.
        #
        # Two things are deliberately out of scope, both of them the same
        # limitation the queue block above already carries. A mood into the
        # queue («aggiungi qualcosa di rilassante alla coda»): queue_add is
        # checked first, so that phrase keeps behaving as it did. And an
        # explicit source override («dalla mia musica metti qualcosa di
        # rilassante» / "from my music, play something relaxing"): those do not
        # start as a play request, so the anchor above turns them down and they
        # fall through to the local-prefix path unchanged. The UI source
        # selector is what decides where a mood comes from — exactly like a
        # queued song. Worth knowing that this makes the most natural way to
        # ask for a local mood out loud not work; the selector is the answer
        # today, and lifting it means letting the prefix run first.
        if self.mood is not None and P["mood_another"].search(t):
            self._mood_turn = True
            return (self._unable("genres", "years", say="no_moods")
                    or self._play_mood(source))
        m = P["mood"].search(t)
        if m:
            tail = m.group(1).strip()
            key = moods.match_mood(tail, self._mood_words)
            if key:
                refused = self._unable("genres", "years", say="no_moods")
                if refused is not None:
                    return refused
                self.mood = {"key": key, "used": []}
                self.mood_until = self.now() + MOOD_TTL
                self._mood_turn = True
                res = self._play_mood(source)
                # A mood with nothing to offer is not an answer: fall through
                # and let the rest of the routing have the phrase. "play some
                # Fun" names a band, and an empty mood must not be why it
                # stops being looked for.
                if getattr(res, "kind", None) != "mood_empty":
                    return res
                self._mood_turn = False

        # A play command carries a title after the verb; its transport-sounding
        # words ("Don't Stop Me Now" -> "stop") must NOT be mistaken for
        # transport controls, or the song is never played. "in pausa"/"on pause"
        # stays an explicit pause even with a play verb ("metti in pausa").
        is_play = bool(P["is_play"].search(t))

        # 0d) spoken media — a jump within the track, a book by name. Ahead of
        # step 1 because «avanti»/«indietro» are next/prev there. See
        # intents_spoken.py.
        res = self._route_spoken(t, P, is_play)
        if res is not None:
            return res

        # 1) transport & info (source-independent) — see intents_transport.py.
        res = self._route_transport(t, P, is_play)
        if res is not None:
            return res

        # 2) choose from the last read-out list by position. Accepts a digit or a
        # spoken number word ("la 2" / "the two", "numero tre" / "number three");
        # ASR gives words, not digits. The explicit forms answer even with no
        # open list (helpful hint); a bare numeral only counts as a pick while a
        # list is open, so it can't swallow an unrelated one-word command.
        #
        # ``[^\W_]`` and not ``[a-z0-9]``: four of the five languages say a
        # position with an accent on it, and ORDINAL_WORDS holds them in the
        # spelling the recogniser writes. An ASCII class refused the word
        # before the table was ever asked, so a bare «troisième», «fünfte» or
        # «séptima» — the whole of a very ordinary answer to a read-out list —
        # fell through to the generic branches and came back "non ho capito".
        # The three packs that widened their OWN classes (de.py, fr.py, es.py)
        # were each fixing half of this; ``\W`` is Unicode-aware and fixes it
        # for every language at once, including the next one.
        opened = bool(self.candidates)
        m = P["choose_number"].match(t)
        number = _as_number(m.group(1), ordinals=opened) if m else None
        if number is None:
            m = P["choose_article"].match(t)
            number = _as_number(m.group(1), ordinals=opened) if m else None
            if number is not None and number > MAX_SPOKEN_PICK:
                number = None
        if number is None and opened:
            # With no article, «metti 2» and a bare «due»: only a row that is
            # there, because "play 22" is also a song.
            m = P["choose_bare"].match(t)
            number = _as_number(m.group(1), ordinals=True) if m else None
            if number is not None and not (
                    m.start(1) == 0 or 1 <= number <= len(self.candidates)):
                number = None
        if number is not None:
            # A pick from a room-opened list keeps playing in that room (unless
            # this very turn names another one — then self.lms already points
            # there and tagging is the caller's job).
            pick_lms, room_suffix = self._pick_client()
            picked = actions.choose_from(pick_lms, self.candidates, number,
                                         mode=self.cand_mode, guard=self._guard)
            if getattr(picked, "ok", False):
                self._used_list()
            return self._tag(
                self._tag(picked, self._source_suffix(self.cand_source)),
                room_suffix)

        # 2c) the answer to a yes/no question this router asked last turn (see
        # ConversationState._offer). Only while one is open — «no» is a word
        # people say to a hi-fi for other reasons, and a bare «sì» is not a
        # command at all — and here rather than lower down because everything
        # below reads the sentence as a request for music: «ok» would be looked
        # for as a title, and the question it was answering would be gone by
        # the time anybody noticed.
        if self.offer is not None:
            if P["yes"].match(t):
                return self._answer_offer(True)
            if P["no"].match(t):
                return self._answer_offer(False)

        # 3) explicit source override phrases (win over the selector).
        #
        # What they override is WHERE the music comes from, and only that. The
        # capture is the original sentence minus the source phrase — verb and
        # all, which is why neither template swallows the verb any more — and
        # it re-enters the ladder at the four branches that play something
        # (album 5, playlist 6, artist 7, generic 8; see
        # ``Router._PLAY_BRANCHES``). Until it did, naming a service said both
        # where AND what: «da qobuz metti canzoni dei Pink Floyd» was handed to
        # play_song, which read "canzoni" as the title and played the first
        # thing Qobuz offered — a lullaby cover, not the band.
        #
        # It re-enters at step 5 and nowhere earlier. Steps 0-2 (queue, mood,
        # transport, picks) have already run against the full sentence, which
        # is this one plus two words; step 4's `albums_list` is a question about
        # the local disk by definition, `toptracks` opens a read-out rather than
        # a play, and `name_pick` would answer from a remembered source while
        # the user was naming a different one. All three keep today's
        # precedence, where this branch wins.
        m = P["local_prefix"].search(t) or P["local_suffix"].search(t)
        if m:
            return self._local_play(self._bare(m.group(1)), P)
        for service in self.services:
            # Both word orders: «da Qobuz metti X» and «metti X da Qobuz». The
            # second one ends on the service name, which is the only place a
            # sound-alike that is also a real word can be read as one — see
            # ``parsing._SERVICE_SOUNDS_FINAL``.
            m = (re.search(P["service"].format(s=_service_re(service)), t, re.I)
                 or re.search(
                     P["service_suffix"].format(s=_service_re(service, final=True)),
                     t, re.I))
            if m:
                return self._service_play(self._bare(m.group(1)), service, P)

        # 4) lists that open a numbered choice
        m = P["albums_list"].search(t)
        if m:  # "quali album ho di X" / "which albums do I have by X" -> local
            return (self._unable("local_library", say="no_local_library")
                    or self._remember(
                        actions.local_albums_list(self.lms, m.group(1).strip(),
                                                  guard=self._guard), "local"))
        m = P["toptracks"].search(t)
        if m:  # top tracks -> streaming (selected or default service)
            stream, name, offline = self._streaming(source)
            res = actions.top_tracks_list(stream, m.group(1).strip(),
                                          guard=self._guard)
            if offline:
                return self._if_searched(res, msg("no_service_online", system=self._system_label()))
            return self._remember(res, name)

        # 4b) name-based choice from the last read-out list (only while a list is
        # open). "metti Supernatural" / "play Supernatural" / bare "Supernatural"
        # -> the remembered candidate, never a fresh whole-library search.
        # choose_by_name returns None when nothing matches ("not a selection"),
        # so routing continues to the generic branches below.
        chosen = self._pick_by_name(t, P)
        if chosen is not None:
            return chosen

        # 5) album — streaming or local per selector
        m = P["album"].search(t)
        if m:
            return self._resolve(m[m.lastindex].strip(), actions.play_album, source)

        # 6) playlist (streaming: selected or default service)
        m = P["playlist"].search(t)
        if m:
            arg = m.group(1).strip()
            stream, name, offline = self._streaming(source)
            res = actions.play_playlist(stream, arg, guard=self._guard)
            if offline:
                return self._if_searched(res, msg("no_service_online", system=self._system_label()))
            # Like album, artist and song: a service that took the playlist
            # and played none of it is a reason to ask the next one, not a
            # reason to stop. (This branch builds its own answer instead of
            # going through _resolve because a playlist is never resolved
            # against the local library.)
            res, name = self._retry_elsewhere(
                res, name, lambda alt: actions.play_playlist(alt, arg,
                                                             guard=self._guard))
            return self._tag(res, self._source_suffix(name))

        # 7) artist — streaming or local per selector. The local half is NOT
        # play_local: a request that named a category must not be answered from
        # another one, and the generic resolver read back "intendevi?" over a
        # band whose name also matched two tracks. See library.play_local_artist.
        m = P["artist"].search(t)
        if m:
            return self._resolve(m.group(1).strip(), actions.play_artist, source,
                                 local_fn=actions.play_local_artist)

        # 8) generic play — streaming or local per selector. Steps 5-7 have
        # already declined, so only the generic branch may answer here — which
        # is why this does not go through ``_play_query``, and ``_play_query``
        # says so.
        m = P["generic_play"].search(t)
        if not m and "generic_play_suffix" in P:  # EN: "put Dark Side on"
            m = P["generic_play_suffix"].match(t)
        if m:
            return self._resolve(m.group(1).strip(), actions.play_song, source)

        # Ultima spiaggia: il verbo mal sentito. Qui e non prima, ed è la
        # scelta che rende la cosa sicura — si tenta solo su una frase che
        # OGNI passo qui sopra ha già rifiutato, quindi niente che oggi
        # funziona può cambiare comportamento. Una riparazione applicata in
        # cima intercetterebbe invece frasi che il router capiva benissimo:
        # «letti sfatti» diventerebbe «metti sfatti» anche quando un elenco
        # aperto lo avrebbe letto come una scelta.
        #
        # Misurato su 24 registrazioni vere (tools/record_titles.py +
        # tools/asr_titles_bench.py): Whisper scrive «Matti» per «metti» in
        # due terzi dei comandi e il titolo lo prende giusto, quindi il turno
        # moriva qui con la risposta in mano. Da 10 comandi su 24 che
        # arrivavano alla ricerca a 20, punteggio medio 0.349 -> 0.795.
        # Vale per tutti e tre i modelli Whisper provati: non è taglia.
        if not repaired and getattr(self, "_may_repair", True):
            mended = repair_play_verb(t, getattr(self, "_verbs", ()))
            if mended:
                return self._route(mended, source, P, repaired=True)

        self._unmatched = True
        return actions.ActionResult(msg("router_fallback"), ok=False)

    def _pick_by_name(self, t: str, P: dict):
        """Step 4b: the row of the open list that ``t`` names, acted on — or
        ``None`` when no list is open or no row is called that."""
        m = P["name_pick"].match(t) if self.candidates else None
        if not m:
            return None
        pick_lms, room_suffix = self._pick_client()
        chosen = actions.choose_by_name(
            pick_lms, self.candidates, m.group(1).strip(),
            mode=self.cand_mode, guard=self._guard)
        if chosen is None:
            return None
        if getattr(chosen, "ok", False):
            self._used_list()
        return self._tag(
            self._tag(chosen, self._source_suffix(self.cand_source)),
            room_suffix)
