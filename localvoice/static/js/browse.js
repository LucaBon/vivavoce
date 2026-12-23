// Material Skin, opened inside the page instead of in another tab.
//
// The link at the bottom of the page has always worked and still does: when
// the server sends no browse path — Material living somewhere other than the
// LMS we talk to — this module wires nothing and the click leaves the app the
// way it did before. With a path, the click opens a panel over the scrolling
// area and the microphone stays where it is, one tap away.
//
// The iframe is loaded lazily, at the first open: Material is a whole
// application, and every visit to the page should not pay for it. Closing
// keeps the src, so re-opening lands back where the user was.

import { $, tokenRefused, withToken } from "./util.js";
import { ui } from "./i18n.js";

let path = "";       // where to point the frame; "" = no panel, plain link
let loaded = false;  // the frame has been given its src

// Focus follows the panel. Opening hides the link that was just activated
// (every other child of .content goes), so focus left on it would sit on an
// invisible element and the next Tab would start from nowhere; closing puts it
// back on the link, where a keyboard or screen-reader user left off.
function open() {
  const frame = $("browseframe");
  if (!loaded) { frame.src = path; loaded = true; }
  $("browse").hidden = false;
  document.body.classList.add("browsing");
  $("browseclose").focus();
}

export function close() {
  const wasOpen = !$("browse").hidden;
  $("browse").hidden = true;
  document.body.classList.remove("browsing");
  // A kid-safe lock hides the link before closing: focus cannot land on a
  // display:none element, so it goes to the text box instead of <body>.
  if (wasOpen) ($("material").offsetParent ? $("material") : $("text")).focus();
}

// With an --api-token the frame would only show the refusal, so the question
// is asked out here first. Without one there is nothing to ask.
async function allowed() {
  if (loaded) return true;
  try {
    return !tokenRefused(await withToken(() => fetch(path), ui("token_ask")));
  } catch (e) { return true; }  // unreachable: the frame says so itself
}

export function initBrowse() {
  path = (window.VIVAVOCE_CFG || {}).browse || "";
  if (!path) return;
  $("material").addEventListener("click", async (e) => {
    e.preventDefault();
    if (window.VIVAVOCE_CFG.token && !(await allowed())) return;
    open();
    // A history entry, so the phone's Back button closes the panel rather
    // than leaving the app — which is what "back" means from in here.
    history.pushState({ browse: true }, "");
  });
  // Closes directly, and deliberately not with history.back(): navigating
  // inside the iframe adds entries to the JOINT session history while the
  // parent's own state still reads {browse: true}, so after a few taps into
  // Material a back() would step around inside the frame and the close button
  // would look broken. Back still closes, from the other side — the entry
  // pushed above is what the phone's Back button pops first once the frame
  // has nowhere left to go.
  $("browseclose").onclick = close;
  window.addEventListener("popstate", close);
  // Esc closes it like the button does. Only from this page: a key pressed
  // inside Material stays Material's (its own dialogs close on Esc).
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !$("browse").hidden) close();
  });
}

// Kid-safe: a locked device does not get the door to a UI that can start
// anything at all by touch. Called from renderKidsafe(), which applyUI() also
// calls, so this survives a language change without a hook of its own.
//
// A defence of the interface, not of the server: whoever knows the URL still
// reaches it. The external link had the same hole and had it in plain sight,
// so this is strictly less open than before, and the honest place for the
// real gate is the router, where the voice commands are already refused.
export function applyBrowse(kidsafe) {
  const blocked = !!(kidsafe && kidsafe.enabled && kidsafe.locked);
  $("material").style.display = blocked ? "none" : "";
  if (blocked) close();
}
