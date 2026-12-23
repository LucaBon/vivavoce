// Settings panel wiring: wake-word field, music-source selector and the
// player (room) selector. Page-level config the server injects (the streaming
// services actually installed on the LMS) reaches us via window.VIVAVOCE_CFG,
// set by a tiny inline script in index.html so the substitution keeps working
// with the JS served as static files.

import { $ } from "./util.js";
import { ui } from "./i18n.js";
import { isPro, showProUpsell } from "./pro.js";
import { refreshNowPlaying } from "./nowplaying.js";

// --- wake-word field (used by the mic recogniser) ---
export const wakeWord = () => $("wakeword").value.trim() || "vivavoce";

// What the SERVER engine listens for: the house's phrase, which is not this
// field's when the server refused what was typed here, or was never told.
// Unknown until the server says so, and then the field is the best guess.
let housePhrase = "";
export const serverWakePhrase = () => housePhrase || wakeWord();

// Each hint quotes the phrase of the engine it describes.
export function syncWakeLabel() {
  for (const [id, phrase] of [["wwlabel", wakeWord()],
                              ["wwlabel_srv", serverWakePhrase()]]) {
    const el = $(id);
    if (el) el.textContent = phrase;
  }
}

// --- music source selector (auto / local / streaming services) ---
// The server substitutes __SERVICES__ with the streaming services this music
// system actually has, so e.g. Qobuz only shows up when it is there, and
// __SERVICE_LABELS__ with how each one is spelled out loud. No table here:
// the spelling belongs to the backend — LMS says «TIDAL», MusicAssistant
// writes a provider `apple_music` and says «Apple Music» — and a table in the
// page could only ever know the services LMS has. The fallback to the key
// itself is for a server too old to send the map.
const SERVICES = (window.VIVAVOCE_CFG || {}).services || [];
const SERVICE_LABELS = (window.VIVAVOCE_CFG || {}).serviceLabels || {};
export function buildSourceOptions() {
  const sel = $("source");
  const cur = sel.value || localStorage.getItem("source") || "auto";
  const opts = [["auto", ui("src_auto")], ["local", ui("src_local")]]
    .concat(SERVICES.map(s => [s, ui("src_only") + (SERVICE_LABELS[s] || s)]));
  // Built as nodes, not markup: the labels come from the music server.
  sel.replaceChildren(...opts.map(([v, n]) => {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = n;
    return o;
  }));
  // A saved service that is no longer offered falls back to auto.
  sel.value = opts.some(([v]) => v === cur) ? cur : "auto";
  sel.onchange = () => localStorage.setItem("source", sel.value);
}
export const currentSource = () => $("source").value || "auto";

// --- Player (room) selector — a Pro feature, like its voice form
// («metti … in cucina», both enforced server-side). Filled from /players;
// hidden while the house has a single player; locked (padlock + upsell) on
// the free tier. The choice is per-device (localStorage) and rides along on
// /api/v1/command, /player, /nowplaying — only when Pro, so a stale value is inert.
export const currentPlayer = () => (isPro() ? localStorage.getItem("player") || "" : "");
let PLAYERS = [], PLAYERS_CURRENT = "";
export function renderPlayers() {
  const row = $("playerrow"), sel = $("player");
  if (PLAYERS.length <= 1) { row.style.display = "none"; return; }
  row.style.display = "";
  sel.innerHTML = "";
  PLAYERS.forEach(p => {
    const o = document.createElement("option");
    o.value = p.id;
    o.textContent = p.name;
    sel.appendChild(o);
  });
  const cur = currentPlayer();
  sel.value = (cur && PLAYERS.some(p => p.id === cur)) ? cur
            : (PLAYERS_CURRENT || PLAYERS[0].id);
  // NOT `disabled`: a disabled control dispatches no events at all, so the
  // padlock next to it was the one thing on this panel that did nothing when
  // tapped — the gesture that most obviously means "tell me about this".
  // aria-disabled says the same thing to assistive tech, and the handlers
  // below both refuse the change and answer the question.
  sel.setAttribute("aria-disabled", isPro() ? "false" : "true");
  sel.classList.toggle("locked", !isPro());
  $("playerlock").hidden = isPro();
}
// The screenshot harness feeds the selector without a backend.
export function setPlayersData(players, current) {
  PLAYERS = players; PLAYERS_CURRENT = current || "";
}
async function loadPlayers() {
  try {
    const r = await fetch("/players");
    const d = await r.json();
    if (!d.ok || !Array.isArray(d.players)) return;
    PLAYERS = d.players;
    PLAYERS_CURRENT = d.current || "";
    renderPlayers();
  } catch (e) { /* static/offline: the row stays hidden */ }
}

// --- the wake phrase, household-wide ---------------------------------------
// It used to live only in this browser's localStorage, which was enough while
// only this browser could hear it. The server engine listens on behalf of
// every device in the house, so the server holds the answer and localStorage
// becomes the offline fallback — the browser engine still has to work with
// the server unreachable, or a network hiccup would take the microphone with
// it.
const PHRASE_SAVE_DEBOUNCE_MS = 700;
let phraseTimer = null;

// Set while this device's phrase is not the house's: refused, not delivered,
// or typed a moment ago. It is what keeps the next page load from replacing
// the phrase in silence, and it never pushes the phrase to the house by
// itself: by then somebody else may have chosen another one.
const OWN_PHRASE = "wakeword_own";
const ownPhrase = () => localStorage.getItem(OWN_PHRASE) === "1";

function showPhraseMessage(text, bad) {
  const box = $("wakewordmsg");
  if (!box) return;
  box.textContent = text || "";
  box.style.display = text ? "" : "none";
  box.classList.toggle("warn", !!bad);
}

/** The server said what it listens for: this device follows, unless its
 * phrase is its own. */
function setHousePhrase(phrase) {
  housePhrase = phrase;
  if (wakeWord() === phrase) {
    localStorage.removeItem(OWN_PHRASE);
  } else if (!ownPhrase()) {
    $("wakeword").value = phrase;
    localStorage.setItem("wakeword", phrase);
  }
  syncWakeLabel();
}

/** The same news from a running server stream, which repeats it: only a
 * change counts. The first one is just noted — a chunk cannot say whether
 * anybody ever CHOSE that phrase, and loadPhrase explains what adopting a
 * mere default would delete. */
export function heardHousePhrase(phrase) {
  if (phrase === housePhrase) return;
  if (housePhrase) { setHousePhrase(phrase); return; }
  housePhrase = phrase;
  syncWakeLabel();
}

async function fetchHousePhrase() {
  try {
    const d = await (await fetch("/wakeword/phrase")).json();
    return d.ok && d.phrase ? d : null;
  } catch (e) { return null; }  // offline
}

// One save at a time, and only of what the field still says: the lexicon
// check can take seconds, and two saves crossing on the server would leave
// the house with the one that finished last instead of the one typed last.
let saving = Promise.resolve();
function savePhrase(phrase) {
  saving = saving.then(() => (phrase === wakeWord() ? sendPhrase(phrase) : null));
}

async function sendPhrase(phrase) {
  localStorage.setItem(OWN_PHRASE, "1");  // until the house has it
  let d = null;
  try {
    const r = await fetch("/wakeword/phrase", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phrase }),
    });
    d = await r.json();
  } catch (e) { /* not delivered: said below */ }
  if (d && d.ok) {
    setHousePhrase(phrase);
    // `unverified` means the lexicon check could not vouch for itself, so
    // the phrase was saved without being checked. Saying so is the point:
    // a check that has silently stopped working accepts invented phrases
    // that then never fire, which is the failure the check exists for.
    if (phrase === wakeWord()) {
      showPhraseMessage(ui(d.unverified ? "wake_phrase_unverified" : "wake_phrase_saved"),
                        !!d.unverified);
    }
    return;
  }
  // "unavailable" is a server that keeps no phrase for the house: nothing the
  // user can do about it, and no other phrase to confuse this one with.
  if (d && d.error === "unavailable") { showPhraseMessage("", false); return; }
  // Everything else leaves two phrases in the house: this one, for the
  // browser engine on this device (it has no lexicon and hears anything), and
  // the previous one everywhere else. Say why, and then which is which —
  // asked of the server now, because another device may have changed it.
  const why = whyNotSaved(d);
  const house = await fetchHousePhrase();
  if (phrase !== wakeWord()) return;  // already typing another
  if (house) setHousePhrase(house.phrase);
  showPhraseMessage(housePhrase === phrase ? ui("wake_phrase_saved")
    : why + " " + ui("wake_phrase_split")(phrase, housePhrase),
                    housePhrase !== phrase);
}

// What the server answers is a token, not its exception text: the detail
// named the data directory and this endpoint answers anything on the LAN
// (see audio_api._failed, which logs it instead). "save_failed" is worth a
// sentence of its own — it is the case a household can act on.
function whyNotSaved(d) {
  if (!d) return ui("wake_phrase_offline");
  if (d.error === "out_of_vocabulary") return ui("wake_phrase_rejected")(d.words || []);
  if (d.error === "save_failed") return ui("wake_phrase_save_failed");
  return ui("wake_phrase_failed")(d.error);
}

async function loadPhrase() {
  const d = await fetchHousePhrase();
  if (!d) return;  // offline: localStorage already filled the field
  const local = wakeWord();
  // `stored` is the whole reason this is not a plain assignment. An
  // unconfigured house answers "vivavoce" because that is the DEFAULT, not
  // because anybody chose it — and before this endpoint existed the phrase
  // lived only in each browser's localStorage. Overwriting on that answer
  // silently deleted the only copy of a phrase a household had been using
  // for months, on the first page load after the update. So it migrates UP
  // instead: once it lands, the rest of the house inherits it.
  if (!d.stored && local !== d.phrase) {
    housePhrase = d.phrase;
    syncWakeLabel();
    savePhrase(local);
    return;
  }
  setHousePhrase(d.phrase);
  if (wakeWord() !== d.phrase) {
    showPhraseMessage(ui("wake_phrase_split")(local, d.phrase), true);
  }
}

export function initSettings() {
  $("wakeword").value = localStorage.getItem("wakeword") || "vivavoce";
  syncWakeLabel();
  $("wakeword").oninput = () => {
    // Local first and unconditionally: the browser engine answers to this
    // immediately, whatever the server later says about it.
    localStorage.setItem("wakeword", $("wakeword").value);
    localStorage.setItem(OWN_PHRASE, "1");  // cleared once the house has it
    syncWakeLabel();
    showPhraseMessage("", false);
    clearTimeout(phraseTimer);
    // Debounced: oninput fires per keystroke, and "v", "vi", "viv" are three
    // phrases the house would each be told to listen for.
    const phrase = wakeWord();
    phraseTimer = setTimeout(() => savePhrase(phrase), PHRASE_SAVE_DEBOUNCE_MS);
  };
  loadPhrase();

  buildSourceOptions();

  $("playerrow").addEventListener("click", (e) => {
    if (!isPro() && PLAYERS.length > 1) { e.preventDefault(); showProUpsell(); }
  });
  $("player").onchange = () => {
    if (!isPro()) {         // locked, not disabled: put the choice back
      renderPlayers();
      showProUpsell();
      return;
    }
    localStorage.setItem("player", $("player").value);
    refreshNowPlaying();  // the mini-player follows the room immediately
  };
  loadPlayers();
}
