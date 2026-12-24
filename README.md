# 🎵 Vivavoce

[![CI](https://github.com/LucaBon/vivavoce/actions/workflows/ci.yml/badge.svg)](https://github.com/LucaBon/vivavoce/actions/workflows/ci.yml)

> **Ask for a song. The right one plays, or Vivavoce asks you.**

Voice control for the hi-fi you already have: **[Lyrion Music Server](https://lyrion.org/)
(LMS, Squeezebox), [Daphile](https://www.daphile.com/) or
[Music Assistant](https://www.music-assistant.io/)**, and by voice through
**Home Assistant**. It is a web page served from your own network, in English,
Italian, Spanish, French or German. No account, no LLM. Vivavoce sends only
commands: the audio path of your system is not touched.

```text
You:  play Comfortably Numb by Pink Floyd
App:  Playing Comfortably Numb by Pink Floyd.

You:  play Another Brick in the Wall
App:  I found several for Another Brick in the Wall.
      1: Another Brick in the Wall, Pt. 1 by Pink Floyd, 2: … Pt. 2 …, 3: … Pt. 3 ….
      Which one should I play?
You:  play number 2            ← or tap the "2" button on screen
App:  Playing Another Brick in the Wall, Pt. 2.
```

**[Try it in your browser](https://lucabon.github.io/vivavoce/demo/)**: the real
engine on a pretend hi-fi, nothing to install.

## Works with

| Your system | What you need | Good to know |
|---|---|---|
| **LMS / Lyrion / Daphile** | A server on your network with one active player. For streaming, the TIDAL, Qobuz or Spotty plugin, logged in. | Found on the network by itself. Checked on a real LMS 9 with Qobuz. |
| **Music Assistant** | Its address (port 8095) and a token from its *Settings → Profile*. | Reaches the speakers Music Assistant drives: DLNA, Chromecast, Sonos, AirPlay. So far tested only against a simulated server: [reports welcome](https://github.com/LucaBon/vivavoce/issues). No Material Skin panel (an LMS plugin) and no search by decade in the library. |
| **Home Assistant** | One of the two above for the music. Home Assistant OS or Supervised, 64-bit, for the app. | Runs Vivavoce as an app, and a blueprint lets you ask through Assist, in Italian and English. It is not a HACS integration. |

You speak from any phone, tablet or PC on the same network. **Tap to talk** needs
a browser that recognises speech: Chrome, or Safari on an iPhone. Firefox does
not have it and Edge often fails. The **text box** works in every browser.

## Quick start

**With Docker** (Linux, NAS, 64-bit Raspberry Pi), HTTPS included:

```bash
docker run -d --name vivavoce --network host --restart unless-stopped \
  -v vivavoce-data:/data ghcr.io/lucabon/vivavoce:latest
# open https://<this-host-ip>:8730 from a phone on the same network
# and accept the self-signed certificate warning once: the mic needs HTTPS
```

For **Music Assistant**, add these before the image name:

```bash
  -e VIVAVOCE_BACKEND=musicassistant \
  -e VIVAVOCE_BACKEND_URL=http://<music-assistant-ip>:8095 \
  -e VIVAVOCE_BACKEND_TOKEN=<token> \
```

**As a Home Assistant app**: add this repository's URL under *Settings → Apps →
App store → ⋮ → Repositories* (before Home Assistant 2026.2: *Settings → Add-ons
→ Add-on store*), then install **Vivavoce**. The Music Assistant address and
token go in its options.

**Then ask through Assist**: add one `rest_command` to `configuration.yaml`,
import [`blueprints/vivavoce_assist.yaml`](blueprints/vivavoce_assist.yaml), and
talk to a voice satellite, the phone app or the dashboard. The answer names the
song that started. The blueprint takes requests for music; pause, skip and
volume stay with Home Assistant. Steps and limits:
[DEPLOY.md](DEPLOY.md#home-assistant-voice--talking-to-vivavoce-through-assist).

**Without Docker** (Python ≥ 3.9 and [uv](https://docs.astral.sh/uv/)), from a
copy of this repository:

```bash
uv sync
uv run python localvoice/server.py     # finds the LMS on the LAN
# open http://<this-pc-ip>:8730 — from another device the mic needs HTTPS
```

HTTPS without Docker, autostart, Docker Desktop, installing the page as an app
on your phone: [DEPLOY.md](DEPLOY.md).

## What you can say

| In English | In Italian | What happens |
|---|---|---|
| play Comfortably Numb by Pink Floyd | metti Comfortably Numb dei Pink Floyd | That song, by them |
| play Queen | metti i Queen | The queue fills with Queen |
| play the song Queen | metti la canzone Queen | The song with that title |
| play the album The Wall | metti l'album The Wall | The album |
| which albums do I have by Yes → play number 2 | quali album ho di Yes → metti la 2 | A numbered list, then your pick |
| play Time from Qobuz · from my music play Fragile | metti Time da Qobuz · dalla mia musica metti Fragile | Only that source |
| play something relaxing · play my favourites | metti qualcosa di rilassante · metti i preferiti | A mood, or what you saved |
| add Money to the queue · play Money next | aggiungi Money alla coda · metti Money dopo questa | Without stopping what is on |
| pause · next song · start this song over | pausa · prossima canzone · ricomincia da capo | |
| shuffle · repeat this song | metti in ordine casuale · ripeti questa canzone | |
| turn it down a bit · half volume · mute | abbassa un po' · volume a metà · togli l'audio | See the fixed-volume note below |
| who's singing? · add this to my favourites | chi canta? · aggiungi ai preferiti | About the song that is on |
| turn off in 30 minutes | spegni tra 30 minuti | Sleep timer |
| play Time in the kitchen | metti Time in cucina | Another room (Pro) |
| **what can I say** | **cosa posso dire** | A few sentences that work on your system |

Spanish, French and German have the same commands. Pick the language on the page.
With an [Audiobookshelf](https://www.audiobookshelf.org/) server connected
(`--library audiobookshelf`, `--library-url`, `--library-token`), "play the
audiobook …" plays a book through the same speakers.

## Free and Pro

The core is free and open source (AGPL-3.0), forever, **tap to talk included**. A
one-time **Pro license** — **11,90 €** per household (**8,90 €** at launch), no
subscription — adds these and funds development:

| Free | Pro (one-time license) |
|---|---|
| 🎙️ **Tap to talk**, with the browser's own speech recognition | 🪄 **Hands-free**: a wake word, «vivavoce, play Time» |
| Typed commands, in every browser, over plain HTTP too | 🛋️ **Rooms**: a room selector, and "play Time **in the kitchen**" |
| All search and playback: your library, TIDAL, Qobuz, Spotify, and the question when several songs match | 🧒 **Kid-safe**: a PIN-protected blocklist, enforced on the server for every device *asking Vivavoce*[^kidsafe] |
| Queue, shuffle, repeat, volume, sleep timer, now-playing panel with artwork | 🌍 **Read-back voices**: the reply out loud, with titles and artists in their own language |
| Docker, Home Assistant app or plain Python, HTTPS, install on the phone | 🏠 **Audio that stays at home**: Whisper transcribes on *your* server, not at Google or Apple. Optional install, see [DEPLOY.md](DEPLOY.md#local-speech-recognition-pro-optional) |
| Updates | Future Pro features, and priority on your feedback |

[^kidsafe]: To be exact about what it covers, because a child-safety promise
    deserves it: the blocklist is enforced on the server, so it holds for
    every phone, tablet and PC that asks *Vivavoce* — no browser setting or
    cleared storage gets around it. It is not a lock on the hi-fi: LMS's own
    web UI, Music Assistant's, Material Skin and apps like Squeezer drive the
    system directly, without consulting the blocklist, so they can still play
    anything — including the Material Skin panel inside this page, which is why
    a locked device is not shown the way into it. That is the interface being
    tidy, not a gate: the address still works for whoever knows it. Kid-safe
    makes the voice assistant safe to hand to a child; it does not make the
    whole system child-proof.

**Every install starts with 14 days of full Pro** — no key, no card, no account.
The window opens the first time the server starts and is stored next to the
license, so it cannot be re-armed by clearing the browser. When it ends nothing
breaks and nothing is deleted: you are back to the free column.

Activation is once, online, from the page settings (sold via Lemon Squeezy,
which handles VAT and invoices); after that the license is cached locally and
**works offline forever**, with no phone-home requirement. The check is
deliberately simple and unobfuscated: the key is how you support the project
([the honest details](licenses/PRO-EULA.md)). Refunds follow the Lemon Squeezy
14-day policy.

## Honest caveats

- **A title alone can belong to several artists.** In your own library Vivavoce
  asks which one. On a streaming service it plays the one the service puts first
  and says whose it is: name the artist to choose.
- **A fixed volume stays fixed.** On many hi-fi systems, Daphile included, the
  player's output level is locked. Vivavoce says so instead of "volume down".
- **Not every phrasing is reviewed.** The Spanish, French and German sentences
  have not been checked by a native speaker yet. The page labels are Italian or
  English only, so in those three languages you get answers inside an English
  page. Other languages fall back to Italian for now.
- **The wake word beeps on Android** with the browser's engine: the browser plays
  its own tone every time it starts listening again, and Vivavoce cannot silence
  it. The optional [server-side wake word](DEPLOY.md#server-side-wake-word-pro-optional)
  avoids the restarts.
- **The two server-side voice engines are separate installs.** The published
  Docker image and the Home Assistant app do not include them. `docker compose`
  from this repository builds both, and so does
  `uv sync --group asr --group wakeword-vosk`. With them, and Pro, the page
  carries on by itself where the browser's recognition fails, as it often does
  in Edge; otherwise it says so and offers Chrome.
- **A 32-bit system cannot run local speech recognition.** It can run everything
  else, the server-side wake word included; the published image is 64-bit, so
  build it or use Python. [Why](DEPLOY.md#local-speech-recognition-pro-optional).
- **Qobuz login on LMS can be flaky.** The plugin may refuse the right password a
  few times before it sticks, and then keeps working:
  [what to do](DEPLOY.md#streaming-services-tidal--qobuz--spotify).
- **Spotify needs Premium**, and its audio is lossy (Ogg Vorbis, 320 kbps): on a
  bit-perfect chain TIDAL or Qobuz is the better source. Its search answers
  *every* query, gibberish included, so there Vivavoce never falls back to "play
  the top result": [the details](DEPLOY.md#streaming-services-tidal--qobuz--spotify).
- **Bit-perfect is up to your server**: make sure LMS does not resample for that
  player. Search quality depends on the streaming plugin, and the read-back
  voices on your device and browser.

## Why it doesn't play the wrong song

Matching is rules and scoring, with no LLM, so the same sentence always gets the
same treatment and can be tested.

- **It splits the request** into title, artist and album: "… **by** Pink Floyd",
  "… **from the album** The Wall".
- **It checks the artist.** Among three *Comfortably Numb* it plays Pink Floyd's
  and says so. If you name an artist and the song it found is not theirs, it does
  not start somebody else's: it offers theirs, or says it is not there.
- **It asks** when different songs match, with up to three choices to say or tap.
- **Your library is scored too**: a word like "love" does not start an unrelated
  album, and "aerosmith" plays the artist.
- **It tries again before giving up on what it heard**: the page goes through the
  browser's alternative transcriptions, because foreign titles get mangled.
- **It says where the music comes from.** In "Auto" your library comes first, then
  the default streaming service. If a service is logged out the request goes to
  one that is not, and the reply names it.

## Browsing stays with Material Skin

Good visual apps already exist, and Vivavoce does not reinvent them: browse and
queue with [Material Skin](https://github.com/CDrummond/lms-material) or
[Squeezer](https://f-droid.org/en/packages/uk.org.ngo.squeezer/), and speak to
Vivavoce. On LMS, Material Skin opens **inside the page**, with the microphone
and the text box still on screen. It is Craig Drummond's, running from the
plugin already on your LMS; Vivavoce only serves it under its own address,
because a browser will not frame an HTTP page inside an HTTPS one. Nothing of it
is redistributed here, and nothing about how it works changes.

That makes Vivavoce a front door to your LMS, so trust the machine behind it as
much as this one: [what is forwarded, what is refused, and how to switch it
off](DEPLOY.md#material-skin-inside-the-page).

## Privacy, honestly

- **By default your browser turns voice into text**: Chrome sends the audio to
  **Google**, Safari to **Apple**. That is the browser's doing, and we say it
  plainly. The **text box** is 100% local, and so is speech with the Pro local
  recognition installed. Through Assist, the speech-to-text is the one you set up
  in Home Assistant: Vivavoce receives text.
- Commands go straight to your music server. No telemetry, no account, no
  analytics, and nothing is logged: the server keeps no access log and writes no
  audio and no transcript to disk, ever.
- Only these things reach the internet: the **Pro license** activation, which you
  start, and an at-most-**weekly** re-check (opt out with
  `VIVAVOCE_NO_REVALIDATE=1`; going offline never disables a paid license — the
  machine's hostname goes along as the activation's `instance_name`); album
  **artwork**, which for TIDAL and Qobuz is whatever CDN address the plugin
  reports; and, if you install the optional engines, the **one-time download** of
  the Whisper model (Hugging Face) and of the wake-word model (alphacephei.com).

Full details in [PRIVACY.md](PRIVACY.md).

## What is AI in Vivavoce, and what isn't

- **AI:** turning your voice into text. That is a neural speech model — the
  browser's by default, or Whisper on your own server. The optional server-side
  wake word is a small speech recogniser (Vosk) waiting for the phrase you chose.
  Reading the reply aloud uses your device's own voice synthesis.
- **Not AI:** everything that decides *what you meant*. Once the words are text,
  Vivavoce is rules a person wrote — ordered regexes per language, string
  similarity with fixed thresholds, and a hand-written table of moods to music
  genres. No LLM, no model that learns from you, no profile of you or of anyone
  in your house. It never tries to work out **who** is speaking: the kid-safe
  gate knows only whether *this device* has typed the PIN.

Because it does recognise speech, Vivavoce is an AI system under the EU AI Act
and says so on screen. Which articles apply, which don't, and why:
[docs/ai-act.md](docs/ai-act.md). Households using it at home have no
obligations of their own under the Act (art. 2(10)).

## For developers

`engine/` holds the matching and the music systems, `localvoice/` the web app;
the core uses only the Python standard library. Other programs can send a
sentence to `POST /api/v1/command`: see [docs/api.md](docs/api.md).

<details>
<summary>Repo layout</summary>

| Path | What |
|---|---|
| `engine/actions.py` | Voice-action business logic (matching, ranking, did-you-mean) |
| `engine/player/` | What the engine needs from a music system, and who provides it |
| `engine/lms.py` | LMS JSON-RPC client and streaming search/playback (one backend) |
| `engine/player/musicassistant.py` | Music Assistant client (the other backend) |
| `engine/discovery.py` | LMS LAN auto-discovery (UDP) |
| `engine/blocklist_store.py` | Kid-safe blocklist (store contract) |
| `localvoice/` | Local web app: `server.py`, `router.py`, `index.html` |
| `localvoice/lmsproxy.py` | Reverse proxy to the LMS — what puts Material Skin inside the page |
| `tools/probe_lms.py` | Validate search/playback against a real LMS |
| `tests/` | pytest suite (a simulated transport per backend, no network) |
| `RELEASING.md` | How to cut a release (the version lives in two files + a tag) |
| `docs/api.md` | The HTTP API: `POST /api/v1/command` for external clients, and what every other route is |
| `tests/conftest.py` | Shared fakes + `live_server` (the real handler on a port) |

</details>

```bash
uv run pytest        # no network — a simulated transport stands in for each backend
```

Every push and pull request runs the suite on Python 3.9–3.14 (plus one Windows
job, for the `%APPDATA%` branch), byte-compiles every module, and builds the
Docker image — see [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

Validate against a real LMS (read-only, or `--play` to actually play):

```bash
uv run python tools/probe_lms.py --query "Comfortably Numb dei Pink Floyd"
uv run python tools/probe_lms.py --service qobuz --query "Pink Floyd"
```

## Support

Best-effort via [GitHub Issues](https://github.com/LucaBon/vivavoce/issues) —
one-author project, honest expectations in [SUPPORT.md](SUPPORT.md).

## License

Open-core. The engine, the web server and the free features are **AGPL-3.0**
([LICENSE](LICENSE)). The files under `localvoice/pro/` are proprietary,
covered by the [Pro EULA](licenses/PRO-EULA.md) and unlocked by a one-time
Pro license key. Details in [licenses/README.md](licenses/README.md).

Contributions are welcome on the AGPL core; by opening a PR you agree to the
Developer Certificate of Origin (sign-off), which keeps the open-core split
legally clean.
