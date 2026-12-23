// Who holds the microphone, and when one command capture begins and ends.
//
// Split out of mic.js, which had grown past the 400-line ceiling the repo
// sets itself (see tests/test_packaging.py). The seam is ownership of the
// input device: this module runs the server-side wake word (the beep-free
// engine, see localvoice/pro/vosk_wake.py) and therefore owns the two facts
// every other engine has to ask about —
//
// * is a continuous stream holding the device right now, and
// * has the command capture it opened finished yet?
//
// mic.js keeps the engines that transcribe a command (Web Speech, local ASR)
// and calls in here to start/stop listening and to report a capture's end.
// The dependency runs one way only: nothing here imports mic.js.

import { $, clientId } from "./util.js";
import { ui, setListeningText } from "./i18n.js";
import { serverWakePhrase, heardHousePhrase } from "./settings.js";
import { beep } from "./wakeword.js";
import { readbackOn, speakAiNotice } from "./tts.js";
import { startWakeStream } from "./serverwake.js";

// --- Screen wake lock -------------------------------------------------------
// Hands-free listening dies when the screen sleeps: the tab is frozen, the
// recogniser stops, and the page comes back saying "In ascolto" over nothing.
// A wake lock is exactly the promise being made — "leave this on the counter
// and talk to it" — and it is released the moment listening stops, so a phone
// left on a table does not stay lit.
let wakeLock = null;

async function acquireWakeLock() {
  if (wakeLock || !navigator.wakeLock) return;
  try {
    wakeLock = await navigator.wakeLock.request("screen");
    // The system drops the lock on its own when the tab is hidden; take it
    // back when the page is shown again (below).
    wakeLock.addEventListener("release", () => { wakeLock = null; });
  } catch (e) { /* denied, low battery, unsupported: listening still works */ }
}

function releaseWakeLock() {
  const held = wakeLock;
  wakeLock = null;
  if (held) { try { held.release(); } catch (e) {} }
}

document.addEventListener("visibilitychange", () => {
  if (document.visibilityState !== "visible") return;
  // Re-acquire only if something is still meant to be listening.
  if (serverWakeRunning() || $("mic").classList.contains("listening")) {
    acquireWakeLock();
  }
});

export function micUI(listening) {
  if (listening) acquireWakeLock(); else releaseWakeLock();
  // Art. 50(1) AI Act. Every engine — tap-to-talk, Web Speech wake word,
  // server-side wake word — comes through here to say "I am listening now",
  // which makes this the one place a voice session demonstrably begins.
  // Spoken only when the app has a voice at all (read-back on) or is
  // listening continuously: a silent tap-to-talk in front of the screen is
  // already covered by the notice printed under the microphone, and an app
  // that is mute by design should not start talking to say so.
  if (listening && (readbackOn() || $("wakemode").checked)) speakAiNotice();
  $("mic").classList.toggle("listening", listening);
  $("mic").setAttribute("aria-pressed", listening ? "true" : "false");
  $("micstate").textContent = listening ? ui("micstate_listening") : ui("micstate_idle");
}

// How long one capture may last, for either engine. Web Speech auto-stops on
// its own; MediaRecorder does not, so it needs an explicit cap.
export const LOCALREC_MAX_MS = 30000;

// --- Server-side wake word (Pro): the beep-free alternative to Web Speech's
// continuous listening (see localvoice/pro/vosk_wake.py). It hears the phrase
// the household typed, so the settings field means the same thing whichever
// engine is selected — which is why nothing here overrides it any more.
// Offered as an extra choice alongside the browser engine, not instead of it.
let SERVERWAKE = { available: false, model: null };
let serverWakeStream = null;  // the active startWakeStream() handle, or null

const serverWakeCanUse = () => !!(navigator.mediaDevices && window.AudioContext);
/** The server-side engine could listen right now, whatever the toggle says. */
export const serverWakeUsable = () => SERVERWAKE.available && serverWakeCanUse();
export const serverWakeOn = () => serverWakeUsable() && $("serverwake").checked;

function renderServerWakeRow() {
  $("serverwakerow").style.display =
    (SERVERWAKE.available && serverWakeCanUse()) ? "" : "none";
  syncWakePhrase();
}

// Browser and server are SPOKEN differently — one sentence ("vivavoce metti i
// Pink Floyd") for Web Speech, two steps (phrase, beep, command) for the
// server, which answers "triggered" and nothing after it. One shared hint had
// testers saying phrase and command in a single breath, which can never work:
// the command capture only opens once the trigger has fired.
export function syncWakePhrase() {
  const server = serverWakeOn();
  $("wakehint").style.display = server ? "none" : "";
  $("wakehint_server").style.display = server ? "" : "none";
  // The field stays either way now. It used to disappear for the server
  // engine because that engine could not hear what was in it; the one that
  // replaced it can, so a row labelled "keyword to say" above the phrase the
  // server is listening for is finally telling the truth.
}

export async function refreshServerWake() {
  try {
    const r = await fetch("/wakeword");
    SERVERWAKE = await r.json();
  } catch (e) { SERVERWAKE = { available: false }; }
  renderServerWakeRow();
}

// mode/active (in mic.js, inside initMic) track the Web Speech `rec` object;
// server-side streaming has no such object, so its state lives here and its
// start/stop are wired into the same mic button and wakemode checkbox.
// serverWakeStarting covers the async gap while getUserMedia/startWakeStream
// is still pending: without it, a second click in that window (e.g. while
// the permission prompt is up) sees serverWakeStream still null and starts a
// SECOND concurrent stream, leaking the first one's mic/AudioContext forever.
let serverWakeStarting = false;
// Raised when the session is torn down while that start is still pending.
// stopServerWake() had nothing to stop in that window — serverWakeStream is
// still null — so it no-opped and the pending start then landed anyway:
// the stream was assigned, micUI(true) ran, and the page went on POSTing
// 320 ms chunks to /wakeword/chunk with continuous listening switched off.
let serverWakeCancelled = false;
// The onCommand of a restart asked for while a start was still in flight.
// The two cannot be merged — getUserMedia is already open, and opening a
// second one is the leak serverWakeStarting exists to prevent — so the
// pending start is cancelled and this takes its place when it settles.
// Without the hand-off, switching engine (or unticking and re-ticking
// continuous listening) inside that window cancelled the start and began
// nothing: the box stayed ticked over a page that had stopped listening,
// and only a fresh tap on the microphone brought it back.
let serverWakeQueued = null;

/** Is a server-side wake stream listening right now? */
export const serverWakeRunning = () => serverWakeStream !== null;
/** Is one still opening (getUserMedia/startWakeStream pending)? */
export const serverWakeStartPending = () => serverWakeStarting;

// A command capture is open right now (started by a wake trigger). Chunks go
// out every ~85 ms without waiting for the previous answer, so several are in
// flight at once and more than one can come back triggered:true for the same
// the wake phrase — and the second onTriggered ran captureCommand() again, which
// with Web Speech already running means startManual() -> rec.stop(): the
// capture that had just opened was closed a moment later, and the command was
// never heard. pause() narrows that window, this closes it.
let capturing = false;
let captureWatchdog = null;
// Every way a capture normally ends routes through endCommandCapture(). Every
// way it can fail to start does not: rec.start() throwing is swallowed, so no
// onstart/onend ever comes and the flag above would stay raised forever —
// deafening the wake word for the rest of the session, with the mic still on
// loan. Slightly longer than LOCALREC_MAX_MS, the longest legitimate capture.
const CAPTURE_MAX_MS = LOCALREC_MAX_MS + 5000;

// The server has not answered the last few chunks: the stream keeps trying,
// and meanwhile the page must not claim to be hearing anything.
let serverTrouble = false;
// The phrase the status line last named, to correct it when the house's
// changes — from here or from another device — while this one is listening.
let phraseShown = null;
// Its words the server engine has no pronunciation for. "Say «zorblax»" would
// be a lie; the stream stays open, so choosing another phrase is enough.
let unheard = [];
const wakeStatus = () => {
  if (serverTrouble) return ui("wake_server_lost");
  phraseShown = serverWakePhrase();
  if (unheard.length) return ui("wake_phrase_rejected")(unheard);
  return ui("listening_wake")(phraseShown);
};
setListeningText(() => (serverWakeStream && !capturing ? wakeStatus() : null));

export async function startServerWake(onCommand) {
  const statusEl = $("status");
  serverWakeStarting = true;
  serverWakeCancelled = false;
  let stream, failed = false;
  try {
    stream = await startWakeStream({
      clientId: clientId(),
      onTriggered: () => {
        if (capturing) return;  // a duplicate trigger for the same phrase
        capturing = true;
        clearTimeout(captureWatchdog);
        captureWatchdog = setTimeout(endCommandCapture, CAPTURE_MAX_MS);
        beep();
        // Lend the microphone to the command capture for the length of one
        // command. The input device is exclusive (see startWakeStream): with
        // this stream still holding it, Web Speech / MediaRecorder heard
        // silence and nothing said after the wake phrase was ever understood.
        // endCommandCapture() takes it back when the capture finishes.
        if (serverWakeStream) serverWakeStream.pause();
        onCommand();
      },
      onError: (e) => {
        // stop first: it unconditionally resets the status text, and the
        // error message must be the last write, not the one stopped clobbers.
        stopServerWake();
        statusEl.textContent = ui("mic_error")(e);
      },
      onTrouble: () => { serverTrouble = true; statusEl.textContent = wakeStatus(); },
      onRecovered: () => { serverTrouble = false; statusEl.textContent = wakeStatus(); },
      onPhrase: (phrase, words) => {
        heardHousePhrase(phrase);
        const news = phrase !== phraseShown || words.join() !== unheard.join();
        unheard = words;
        if (news && !capturing) statusEl.textContent = wakeStatus();
      },
      onRefused: (code) => {
        stopServerWake();
        statusEl.textContent = ui("wake_gave_up")(code);
      },
    });
  } catch (e) {
    failed = true;  // onError above already reported it; getUserMedia denied, etc.
  } finally {
    // Before draining the queue below, or the start it hands off to would
    // have this one's `finally` clear the flag out from under it.
    serverWakeStarting = false;
  }
  if (failed) { drainQueuedStart(); return; }
  if (serverWakeCancelled) {
    // Stopped while this was opening: the stop already told the UI listening
    // is over, so hand the microphone back and leave that message standing.
    serverWakeCancelled = false;
    stream.stop();
    drainQueuedStart();
    return;
  }
  serverWakeStream = stream;
  micUI(true);
  statusEl.textContent = wakeStatus();
}

function drainQueuedStart() {
  const queued = serverWakeQueued;
  serverWakeQueued = null;
  if (queued) startServerWake(queued);
}

/** Stop whatever is listening and start again with the engine selected now. */
export function restartServerWake(onCommand) {
  stopServerWake();
  if (serverWakeStarting) { serverWakeQueued = onCommand; return; }
  startServerWake(onCommand);
}

export function stopServerWake() {
  capturing = serverTrouble = false;
  unheard = [];
  serverWakeQueued = null;  // a plain stop is not a restart
  clearTimeout(captureWatchdog);
  if (serverWakeStarting) serverWakeCancelled = true;
  if (serverWakeStream) {
    const s = serverWakeStream;
    serverWakeStream = null;
    s.stop();
  }
  micUI(false);
  $("status").textContent = ui("tap_mic");
}

// The end of a command capture (Web Speech one-shot or local ASR), whatever
// started it. Two things have to happen here, and both were missing:
//
// * give the microphone back to the server-side wake stream, which lent it
//   out at the trigger (see onTriggered) — without this the stream stayed
//   alive but deaf, so the wake phrase worked exactly once per tap;
// * tell the truth in the UI: if that stream is still running in the
//   background (it never stops just because one command was captured), the
//   button and status line must keep showing "listening for <phrase>"
//   instead of going idle, or every command made the mic look switched off.
//
// Called on plain tap-to-talk too, where there is no wake stream and both
// steps degrade to the idle UI: resume() is a no-op unless paused.
//
// `keepStatus` leaves the status line alone: with auto-send off the capture
// ends over "check the text and press Send", and answering that question
// with "tap the microphone" (or "listening for <phrase>") describes a box
// silently waiting for Send as if nothing were waiting at all. The caller
// knows — it is the one that just put the transcript there.
export function endCommandCapture(keepStatus) {
  capturing = false;
  clearTimeout(captureWatchdog);
  if (serverWakeStream) {
    serverWakeStream.resume();
    micUI(true);
    if (!keepStatus) $("status").textContent = wakeStatus();
  } else {
    micUI(false);
    if (!keepStatus) $("status").textContent = ui("tap_mic");
  }
}
