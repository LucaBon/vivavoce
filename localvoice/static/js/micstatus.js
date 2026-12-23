// What the microphone is doing, and the one place that puts it on the page:
// the status line, the button's light and the caption under it.
//
// Six modules used to write their own sentence into the line, each over
// whatever was there. Nobody remembered what had been covered, so anything
// that redrew it for a reason of its own (the hi-fi coming back, a change of
// language) said "tap the microphone and speak" over a microphone that was
// listening. Now they say what HAPPENED, and render() derives the words.
//
// Four things can want the line. Highest first:
//
//   held      a notice about the command in flight; stays until released
//   saying    what the microphone has to say right now: a capture, a question,
//             an error
//   problem   what is wrong with the page: no mic, no HTTPS, no hi-fi
//   standing  what is being listened for in the background, if anything
//
// with one exception, `problemFirst`: a problem that has only just appeared is
// shown over whatever was being said, until something new is said.

import { $ } from "./util.js";
import { ui } from "./i18n.js";

let on = false;              // the button's light: a microphone is open
let locked = false;          // free tier: the button opens the Pro panel
let problem = "default";     // or "nomic" | "nohttps" | "lmsdown" | "offline"
let problemFirst = false;
let held = null;             // a key of the strings tables
let saying = null;           // { key, args }
let standing = null;         // () => [key, ...args], asked at every render

const PROBLEM_TEXT = { nomic: "no_mic", nohttps: "need_https",
                       lmsdown: "lms_down", offline: "offline" };

// What is still true after the line has been redrawn for another reason: each
// of these ends when something else is said, never by itself. The others are
// news (an error, "tap the microphone"), and a redraw is where news gets old.
const GOING_ON = new Set(["listening", "asr_fallback", "say_command", "heard",
                          "asr_working"]);
const isGoingOn = ({ key }) =>
  GOING_ON.has(key) || (key === "check_text" && !!$("text").value.trim());

function words(key, ...args) {
  if (key === "heard") return "… " + args[0];
  const text = ui(key);
  return typeof text === "function" ? text(...args) : text;
}

function line() {
  const wrong = PROBLEM_TEXT[problem];
  if (held) return { text: words(held) };
  if (wrong && (problemFirst || !(saying || standing))) {
    return { text: words(wrong), warn: true };
  }
  if (saying) return { text: words(saying.key, ...saying.args) };
  if (standing) return { text: words(...standing()) };
  // The free tier's knob is visibly off: "tap the microphone and speak" under
  // it contradicts the one thing on screen that is telling the truth.
  return { text: words(locked ? "status_locked" : "status_tap_write") };
}

let drawn = {};              // what is on the page already

function render() {
  const { text, warn = false } = line();
  // Written only when it changes: the line is aria-live, and a screen reader
  // would read the same sentence out again at every redraw.
  if (text !== drawn.text || warn !== drawn.warn) {
    drawn = { text, warn };
    // Only our own strings are ever markup: `heard` is what somebody said.
    if (warn) $("status").innerHTML = '<span class="warn">' + text + "</span>";
    else $("status").textContent = text;
  }
  $("mic").classList.toggle("listening", on);
  $("mic").setAttribute("aria-pressed", on ? "true" : "false");
  $("micstate").textContent = ui(on ? "micstate_listening" : "micstate_idle");
}

/** Say something now: a key of the strings tables and what it takes, or
 *  "heard" and the words. It replaces a notice being held, too. */
export function say(key, ...args) {
  held = null;
  saying = { key, args };
  problemFirst = false;
  render();
}

/** Nothing in particular to say any more: what is being listened for, or that
 *  the microphone is there to be tapped. */
export function rest() {
  if (!standing) { say("tap_mic"); return; }
  held = saying = null;
  problemFirst = false;
  render();
}

/** `key` is over. Does nothing if something else has been said since. */
export function finished(key) {
  if (saying && saying.key === key) rest();
}

/** What goes on being listened for between one command and the next: a
 *  function answering [key, ...args], or null. Shown by rest(). */
export function listensFor(describe) { standing = describe; }

export const isMicOn = () => on;
export function setMicOn(value) { on = value; render(); }

/** Draw it again: another language, or something under it that changed. */
export function refreshStatus() {
  if (saying && !isGoingOn(saying)) saying = null;
  if (!saying && !standing) problemFirst = true;
  render();
}

export function holdStatus(key) { held = key; render(); }
/** Let go of the notice. Answers whether it was still the one on screen. */
export function releaseStatus() {
  const shown = held !== null;
  held = null;
  render();
  return shown;
}

export const getStatusBase = () => problem;
export const setStatusBase = (v) => { problem = v; };

export function setMicLocked(value) {
  if (value === locked) return;
  locked = value;
  if (problem === "default") refreshStatus();
}

// LMS reachability lamp: the header LED turns red and the status line warns.
// Problems with the microphone itself keep their message.
export function setLmsDown(down, offline) {
  document.body.classList.toggle("lmsdown", down);
  // "This device has no network" and "the hi-fi is unreachable" look
  // identical from here — a failed fetch — but they send the user to
  // different rooms. Say which one it is when the browser knows.
  const want = down ? (offline ? "offline" : "lmsdown") : "default";
  if (problem === "nomic" || problem === "nohttps" || problem === want) return;
  problem = want;
  problemFirst = down;
  refreshStatus();
}
