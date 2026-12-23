// Tiny shared helpers: DOM lookup and the per-browser client id.

export const $ = (id) => document.getElementById(id);

// Stable per-browser id so this device's "metti la N" list stays its own on the
// server (two phones don't clobber each other).
export function clientId() {
  let id = localStorage.getItem("vivavoce_client")
        || localStorage.getItem("impianto_client");  // pre-rename installs
  if (!id) {
    id = Math.random().toString(36).slice(2) + Date.now().toString(36);
  }
  localStorage.setItem("vivavoce_client", id);
  return id;
}

// `--api-token`: with one set, the server answers 401 to a command and to the
// Material panel until this browser has shown it. Kept in a cookie because the
// panel is an iframe, whose requests cannot carry a header (httpbase.py reads
// it, and lmsproxy.py keeps it from the music server).
function askToken(question) {
  const given = (window.prompt(question) || "").trim();
  if (!given) return false;
  document.cookie = "vivavoce_token=" + encodeURIComponent(given)
    + "; path=/; max-age=31536000; SameSite=Strict"
    + (location.protocol === "https:" ? "; Secure" : "");
  return true;
}

/** Whether a response is OUR refusal, not the music server's own 401. */
export const tokenRefused = (r) =>
  r.status === 401 && r.headers.get("X-Vivavoce-Token") === "required";

/** Run `request` (a function returning a fetch), asking for the token for as
    long as the server refuses and the person keeps answering. */
export async function withToken(request, question) {
  let r = await request();
  while (tokenRefused(r) && askToken(question)) r = await request();
  return r;
}
