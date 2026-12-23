// Wake-word matching for the continuous (hands-free) listening mode: fuzzy
// token matching against what the recogniser heard, the "listening" beep, and
// the debounce that turns a growing utterance into exactly one command.

import { $ } from "./util.js";
import { ui } from "./i18n.js";
import { handleManualFinal, autosendOn, isSending } from "./chat.js";
import { wakeWord } from "./settings.js";
import { appIsSpeaking } from "./tts.js";

const norm = (s) => (s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");

// A short, self-contained "listening" cue for hands-free wake (no asset/CDN).
//
// The context is closed when the tone ends. Chrome caps a page at ~6 live
// AudioContexts and then makes `new AudioContext()` THROW: leaking one per
// beep meant that after a handful of wake triggers the next context creation
// failed — and with server-side wake word that context is the microphone
// stream itself (serverwake.js), so the failure surfaced as the mic simply
// switching itself off mid-session.
export function beep() {
  try {
    const ac = new (window.AudioContext || window.webkitAudioContext)();
    const o = ac.createOscillator(), g = ac.createGain();
    o.frequency.value = 880; o.connect(g); g.connect(ac.destination);
    g.gain.setValueAtTime(0.0001, ac.currentTime);
    g.gain.exponentialRampToValueAtTime(0.18, ac.currentTime + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, ac.currentTime + 0.18);
    o.start(); o.stop(ac.currentTime + 0.2);
    o.onended = () => { try { ac.close(); } catch (e) {} };
  } catch (e) { /* audio optional */ }
}

// Fuzzy token match so common it-IT mis-hearings of the wake word still fire
// ("vivavoce" vs "viva voce"/"vivavoci"): equal, a near-complete prefix, or
// ≤1 edit.
//
// The prefix rule used to accept any shared 4-character head, which is not a
// mis-hearing rule — it is a "any word that starts the same" rule. Bare
// «viva» fired «vivavoce», and so did anything the recogniser wrote with it
// glued to the next word. The prefix now has to cover most of the longer
// token, which is what a mis-heard ENDING looks like and an unrelated word
// does not.
const PREFIX_MIN_COVERAGE = 0.75;
function tokEq(a, b) {
  if (a === b) return true;
  if (a.length >= 4 && b.length >= 4 && (a.startsWith(b) || b.startsWith(a))
      && Math.min(a.length, b.length) / Math.max(a.length, b.length)
         >= PREFIX_MIN_COVERAGE) return true;
  if (Math.abs(a.length - b.length) > 1) return false;
  let i = 0, j = 0, edits = 0;
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) { i++; j++; }
    else { if (++edits > 1) return false;
      if (a.length > b.length) i++; else if (b.length > a.length) j++; else { i++; j++; } }
  }
  return edits + (a.length - i) + (b.length - j) <= 1;
}

// How many heard words, starting at `i`, spell the phrase once glued
// together — or 0 if none do.
//
// The case token-for-token matching cannot see, and it is not a corner case:
// measured over the 32 real recordings in .sherpa-models/positives-human, the
// recogniser wrote the phrase as two words ("viva voce") in 6 of the 29 it
// heard at all. Token-for-token, a one-word phrase can never match two words,
// so all 6 were dropped — 100% falls to 73% in a quiet room and 82% to 71%
// over music, entirely on where a recogniser chose to put a space.
//
// Compared glued-to-glued so it works both ways round (a two-word phrase
// heard as one, too). Shortest run wins, so the command that follows stays
// whole. Mirrors _run_length_matching() in engine/wakematch.py — the server
// engine answers the same question and must not answer it differently.
function gluedRunLength(nw, ww, start) {
  const glued = ww.join("");
  // A recogniser splits a word in two, not in five; this bound keeps the
  // loop cheap on a long transcript.
  const limit = Math.min(nw.length - start, 2 * ww.length + 1);
  for (let len = 1; len <= limit; len++) {
    if (len === ww.length) continue;   // same word count: the token rule's job
    // A different word count means a space moved, which is already one thing
    // forgiven — so the letters then have to be exactly right. Measured over
    // 120 near-miss clips: allowing an edit on top of the glue as well let
    // «la vita e voce» fire, because "vitavoce" is one edit from "vivavoce".
    // «viva voce» is unaffected: glued, it IS the word.
    if (nw.slice(start, start + len).join("") === glued) return len;
  }
  return 0;
}

// The command is the words AFTER the wake phrase; returns null if the wake
// phrase isn't present (accent/case-insensitive, fuzzy per token).
export function commandAfterWake(text) {
  const ww = norm(wakeWord()).split(/\s+/).filter(Boolean);
  if (!ww.length) return null;
  const words = (text || "").trim().split(/\s+/);
  const nw = words.map(norm);
  for (let i = 0; i < nw.length; i++) {
    if (i + ww.length <= nw.length) {
      let hit = true;
      for (let j = 0; j < ww.length; j++) if (!tokEq(nw[i + j], ww[j])) { hit = false; break; }
      if (hit) return words.slice(i + ww.length).join(" ");
    }
    const run = gluedRunLength(nw, ww, i);
    if (run) return words.slice(i + run).join(" ");
  }
  return null;
}

// How long "yes? tell me the command" stays true after hearing the wake word
// on its own. Long enough to draw breath and speak, short enough that a room
// left alone goes back to ignoring everything it hears.
const ARMED_MS = 10000;

// Wake mode is CONTINUOUS: the recogniser finalises a long phrase in pieces,
// so acting on each piece would fire half-typed commands ("metti Don't",
// "metti Don't stop", ...). Instead we accumulate the whole utterance and send
// the command once, ~1s after you stop talking (debounce), then reset the
// session so the next command starts clean.
//
// Two ways to speak, both supported. One breath — "vivavoce metti i Pink
// Floyd" — or two steps: say the wake word, get asked for the command, say it.
// The second used to be advertised and then not work: saying the wake word
// alone printed "yes? tell me the command", and Chrome ends a continuous
// session every few seconds, so the command arrived in a NEW session whose
// transcript no longer contained the wake word — commandAfterWake() returned
// null and it was discarded in silence, the prompt quietly replaced by
// "listening…" again. Hence `armed`: once the wake word has been heard on its
// own, the next thing said IS the command, session restarts included.
export function createWakeHandler(rec) {
  let capTimer = null;
  let armed = false, armedTimer = null;
  let awaitingReview = false;  // a transcript is in the box, waiting for Send
  // How much of this session's transcript the app said itself. Chrome's
  // `results` are CUMULATIVE for the session, so simply returning early while
  // the app is talking is not enough: the sentence it spoke is re-delivered
  // in every later event of the same session, and would be acted on the
  // moment the loudspeaker fell silent. Everything before this index was
  // heard through the speaker and is not something anybody said.
  let ignoreBefore = 0;
  // This session's command has been acted on. Closing the session makes the
  // recogniser finalise what it already heard, so the same words can come
  // back once more — wake word included — and were sent a second time.
  let handled = false;

  function disarm() { armed = false; clearTimeout(armedTimer); }
  function arm() {
    armed = true;
    clearTimeout(armedTimer);
    armedTimer = setTimeout(() => {
      armed = false;
      $("status").textContent = ui("listening_wake")(wakeWord());
    }, ARMED_MS);
  }

  // Debounced send, shared by both ways of speaking: keep waiting while words
  // keep coming, then fire once and reset the session.
  function sendWhenDone(cmd, alts) {
    clearTimeout(capTimer);
    capTimer = setTimeout(() => {
      disarm();
      // The beep used to fire here, BEFORE the checks below — so a command
      // that was then dropped (another one still in flight) was confirmed
      // out loud and never happened. It now sounds only once the command has
      // actually been handed over; see below.
      // Strip the wake word from each alternative when it carries one; in the
      // two-step flow it doesn't, and the alternative passes through as-is.
      const strip = (s) => { const a = commandAfterWake(s); return a === null ? s : a; };
      const cleanAlts = (alts || []).map(strip).filter((x) => x && x.trim());
      // Through handleManualFinal, not straight to runCommand: this path used
      // to send unconditionally, so "send right after the mic" was a checkbox
      // that did nothing here while governing every other way of speaking.
      awaitingReview = !autosendOn();
      // A command that can't be sent right now must not be confirmed as if
      // it had been: with one already in flight, send() turns this one down.
      // handleManualFinal keeps the words in the box and says so.
      if (autosendOn() && isSending()) awaitingReview = true;
      else beep();                              // confirm: the command is going
      handleManualFinal(cmd, cleanAlts.length ? cleanAlts : [cmd]);
      handled = true;
      try { rec.stop(); } catch (e) {}          // reset the session; onend restarts fresh
    }, 1000);
  }

  function wakeResult(e) {
    if (handled) return;
    // The app is talking: whatever the microphone is picking up right now is
    // the loudspeaker, not the room. Remember how far the transcript has got
    // so the cumulative snapshots that follow don't hand it back to us.
    if (appIsSpeaking()) { ignoreBefore = e.results.length; return; }
    awaitingReview = false;  // something new was said; the old transcript is moot
    // In this browser Chrome's continuous `results` are CUMULATIVE snapshots that
    // grow entry by entry — each one repeats the words before it ("vivavoce",
    // "vivavoce metti", "vivavoce metti Don't", ...), and even final entries do
    // this. Joining them duplicates every word ("vivavoce vivavoce metti ..."),
    // so act on ONE entry: the last, which for a growing utterance is the
    // fullest snapshot of it.
    //
    // Not the LONGEST, which is what this used to take. Snapshots grow within
    // one utterance, but a second utterance in the same session starts a fresh
    // entry — so the two-step flow left ["vivavoce", "pausa"] here, and the
    // longest of those is the wake word. Every command spoken promptly after
    // the prompt was thrown away in favour of the phrase that asked for it,
    // and the panel just asked again.
    const entries = Array.from(e.results, (r) => r).slice(ignoreBefore);
    if (!entries.length) return;  // the whole session so far is our own voice
    const textOf = (r) => ((r && r[0] && r[0].transcript) || "").trim();
    let best = entries[entries.length - 1] || null;
    // One guard kept from the longest-wins rule it replaces: a stray short
    // interim can arrive after a fuller snapshot. When the last entry carries
    // no wake word and none was expected, fall back to the fullest that does.
    if (best && !armed && commandAfterWake(textOf(best)) === null) {
      // The fullest entry that DOES carry the wake word — not merely one
      // longer than the entry that doesn't. Seeding the comparison with that
      // entry made its length the bar to clear, and a stray is routinely
      // longer than the command it arrived after (a television, someone else
      // in the room): the command lost to it and was dropped in silence.
      let withWake = null;
      for (const r of entries) {
        if (commandAfterWake(textOf(r)) !== null
            && (!withWake || textOf(r).length > textOf(withWake).length)) {
          withWake = r;
        }
      }
      if (withWake) best = withWake;
    }
    const txt = textOf(best);
    const alts = best && best.isFinal ? Array.from(best, (a) => a.transcript) : null;

    // Only act on speech that actually contains the wake word: ambient noise
    // (or a session restart every few seconds) must not trigger anything. No cue
    // on merely hearing the word — a single beep confirms only when a real
    // command is sent, so silence stays silent.
    const after = commandAfterWake(txt);        // null when the wake word isn't present
    if (after === null) {
      // No wake word here. Normally that's ambient noise to ignore — unless
      // we just asked for a command, in which case this is it.
      const heard = txt.trim();
      if (armed && heard) {
        $("status").textContent = "… " + heard;
        sendWhenDone(heard, alts);
      } else if (!armed) {
        $("status").textContent = ui("listening_wake")(wakeWord());
      }
      return;
    }
    const cmd = after.trim();
    if (!cmd) {                                 // just the wake word: ask, and wait
      arm();
      $("status").textContent = ui("say_command");
      return;
    }

    disarm();                                   // wake word and command in one breath
    $("status").textContent = "… " + cmd;
    sendWhenDone(cmd, alts);
  }

  return {
    wakeResult,
    // A session's result indices start again from zero, so what we chose to
    // ignore in the last one means nothing in this one. mic.js calls this
    // from rec.onstart, where the other per-session state is already reset.
    newSession: () => { ignoreBefore = 0; handled = false; },
    // mic.js consults this so a session restart mid-question doesn't wipe the
    // "tell me the command" prompt, nor blink the button as if listening had
    // stopped while it is in fact still waiting for an answer.
    isArmed: () => armed,
    // Same idea as isArmed for the status line only: with auto-send off the
    // transcript is sitting in the box under "check the text and press Send",
    // and a session restart must not answer that with "listening…" either.
    isAwaitingReview: () => awaitingReview,
    clearCap: () => {
      clearTimeout(capTimer); disarm();
      awaitingReview = handled = false; ignoreBefore = 0;
    },
  };
}
