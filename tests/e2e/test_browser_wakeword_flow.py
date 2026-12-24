"""The free-text wake word on the browser engine (Web Speech), end to end.

The engine here is the one that has always existed: continuous Web Speech
recognition, matching whatever phrase the user typed in the settings panel.
Its sibling suite, ``test_wakeword_flow.py``, covers the server-side detector.

What makes this worth driving in a browser is the thing a unit test cannot
model: **Chrome ends a continuous session by itself every few seconds** and
the page restarts it. Everything that broke about the two-step flow ("say the
wake word, get asked for the command, say it") lived in that seam — the
command arrived in a session whose transcript no longer held the wake word.
So the fake recogniser below reproduces exactly that: cumulative result
snapshots, and a session that closes on its own after a silent stretch.


**About the fixed waits below.** Most of what is left of ``wait_for_timeout``
here proves a NEGATIVE — that a phrase was *not* taken as a command, that a
session did *not* restart, that a dying recogniser's error did *not* replace
the status line. There is no condition to poll for "nothing ever happens", so
a fixed wait past the window the app could still act in is the right
instrument and not a leftover. Each one names the window it is past. The waits
that had something to wait FOR have been asked to wait for it (see
:func:`_wait_until_quiet`).
"""

# Chrome delivers continuous results as CUMULATIVE snapshots that grow entry
# by entry, and ends the session on its own after a pause. Both behaviours are
# the point of this fake; a recogniser that just echoed one transcript back
# would pass while the real one failed.
FAKE_CONTINUOUS_SPEECH = """
    window.__sr = { sessions: 0, live: null };
    const SESSION_MS = 1200;  // Chrome's own auto-stop, compressed
    class FakeSR {
      constructor() {
        this.continuous = false; this.lang = ""; this.maxAlternatives = 1;
        this.interimResults = false; this._on = false; this._acc = [];
      }
      start() {
        if (this._on) throw new DOMException("busy", "InvalidStateError");
        this._on = true; this._open = false; this._acc = [];
        window.__sr.sessions++; window.__sr.live = this;
        setTimeout(() => { this._open = true; if (this.onstart) this.onstart(); }, 0);
        this._auto = setTimeout(() => this._end(), SESSION_MS);
      }
      stop() {
        // What the specification allows and `lateFinal` turns on: stop() still
        // delivers a final result for the audio already captured.
        if (this._on && window.__sr.lateFinal && this._acc.length) {
          this.sayAll([this._acc[this._acc.length - 1]]);
        }
        this._end();
      }
      _end() {
        if (!this._on) return;
        this._on = false; clearTimeout(this._auto);
        setTimeout(() => { if (this.onend) this.onend(); }, 0);
      }
      // Test hook: fail the way a recogniser can after it has been stopped —
      // Chrome reports "aborted"/"network" on a session already on its way
      // out, and that arrives after whoever stopped it has moved on.
      failLater(error, delayMs) {
        setTimeout(() => {
          if (this.onerror) this.onerror({ error });
        }, delayMs);
      }
      // Test hook: one more heard phrase, delivered the cumulative way.
      say(text) { return this.sayAll([text]); }
      // Test hook: several entries in ONE result event, which is what Chrome
      // does when snapshots arrive faster than the page is scheduled to
      // handle them — the case where the last entry is not the command.
      sayAll(texts) {
        if (!this._on) return "SESSION_CLOSED";
        texts.forEach((t) => this._acc.push(t));
        const results = this._acc.map((t, i) => {
          const alt = { transcript: t };
          return Object.assign([alt], { isFinal: i === this._acc.length - 1,
                                        length: 1 });
        });
        if (this.onresult) this.onresult({ resultIndex: 0, results });
        clearTimeout(this._auto);
        this._auto = setTimeout(() => this._end(), SESSION_MS);
        return "ok";
      }
    }
    window.SpeechRecognition = FakeSR;
    window.webkitSpeechRecognition = FakeSR;
    localStorage.setItem('reclang', 'it');
    localStorage.setItem('source', 'auto');
    localStorage.setItem('pro_hint', '1');
"""


class _ProLicense:
    def is_pro(self):
        return True

    def status(self):
        return {"pro": True}


def _start_browser_wake(page, srv):
    """Boot the page into continuous listening on the Web Speech engine.

    Waits for the app to stop talking before handing back. Switching on
    continuous listening is what says the art. 50(1) notice out loud, and the
    microphone deliberately ignores everything it hears while the loudspeaker
    is going (see appIsSpeaking in static/js/tts.js) — so a test that starts
    speaking immediately is testing a moment the product ignores on purpose.
    Headless Chromium has no voices but still reports `speaking` for about a
    second, which is enough to reproduce it.
    """
    page.add_init_script(FAKE_CONTINUOUS_SPEECH)
    page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")
    page.eval_on_selector("#settings", "el => { el.open = true; }")
    page.check("#wakemode")
    page.wait_for_function("() => window.__sr.sessions >= 1", timeout=5000)
    _wait_until_quiet(page)


def _wait_until_quiet(page):
    """Block until the app's own voice has finished and its echo tail run out.

    The second half is a fixed wait and stays one. ``appIsSpeaking`` is on
    ``window.vivavoce`` and is the same function the microphone guard calls,
    so polling it looks like the obvious improvement — and it is not, because
    headless Chromium has no voices: ``speechSynthesis.speaking`` never goes
    true, no ``onend`` ever fires, and the function answers from
    ``START_GRACE_MS`` (400 ms) instead of from the echo tail. Measured: three
    tests in this file started failing. What is actually being waited out here
    is the app's own ``ECHO_TAIL_MS``, which nothing on the page reports.
    """
    page.wait_for_function(
        "() => !speechSynthesis.speaking && !speechSynthesis.pending",
        timeout=8000)
    page.wait_for_timeout(1000)  # ECHO_TAIL_MS in tts.js, plus a little


def _say(page, text):
    """Speak into whichever session is live, as soon as one is.

    The fake ends a session 1200 ms after the last thing said and the page
    reopens it 350 ms later, forever: nearly a quarter of the time there is no
    session, ``say()`` answers SESSION_CLOSED and nobody hears the phrase. This
    used to ignore that answer, and a test failed whenever the machine's timing
    put its phrase in the gap — about one run in eight for the one below about
    auto-send. Finding the session and speaking into it are one step in the
    page, or the session could close between the two.
    """
    page.wait_for_function(
        "(text) => { const s = window.__sr.live;"
        "            return !!s && s._open && s.say(text) === 'ok'; }",
        arg=text, timeout=5000)


def _wait_new_session(page):
    """Wait out one of Chrome's self-inflicted session restarts."""
    before = page.evaluate("window.__sr.sessions")
    page.wait_for_function(f"() => window.__sr.sessions > {before}", timeout=5000)
    page.wait_for_timeout(120)  # let onstart land


def _bubbles(page):
    return page.evaluate(
        "[...document.querySelectorAll('#log .bubble')].map(b => b.textContent)")


def test_wake_word_alone_then_command_in_a_later_session(page, web):
    # The two-step flow the panel advertises. It used to be dead on arrival:
    # the prompt appeared, Chrome recycled the session, and the command landed
    # in a transcript with no wake word in it — discarded without a word.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)

    _say(page, "vivavoce")
    page.wait_for_function(
        "() => document.getElementById('status').textContent.includes('Dimmi il comando')",
        timeout=3000)

    _wait_new_session(page)
    # The question must still stand: still asking, still visibly listening.
    assert "Dimmi il comando" in page.eval_on_selector("#status", "el => el.textContent")
    assert page.eval_on_selector("#mic", "el => el.classList.contains('listening')")

    _say(page, "pausa")
    page.wait_for_function(
        "() => [...document.querySelectorAll('#log .bubble')]"
        "        .some(b => b.textContent === 'pausa')", timeout=5000)
    assert "pausa" in _bubbles(page)


def test_wake_word_alone_then_command_in_the_same_session(page, web):
    # The prompt answered promptly, before Chrome recycles anything. This
    # leaves two independent entries in one session — ["vivavoce", "pausa"] —
    # and the handler used to act on the LONGEST of them, which is the wake
    # word: the command was dropped and the panel simply asked again.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)

    _say(page, "vivavoce")
    page.wait_for_function(
        "() => document.getElementById('status').textContent.includes('Dimmi il comando')",
        timeout=3000)
    _say(page, "pausa")
    page.wait_for_function(
        "() => [...document.querySelectorAll('#log .bubble')]"
        "        .some(b => b.textContent === 'pausa')", timeout=5000)
    assert "pausa" in _bubbles(page)


def test_wake_word_and_command_in_one_breath_still_works(page, web):
    # The original grammar must survive the two-step one being added.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)

    _say(page, "vivavoce")
    _say(page, "vivavoce pausa")  # cumulative, the way Chrome grows a phrase
    page.wait_for_function(
        "() => [...document.querySelectorAll('#log .bubble')]"
        "        .some(b => b.textContent === 'pausa')", timeout=5000)
    # The wake word is stripped: what reaches /api/v1/command is the command alone.
    assert "pausa" in _bubbles(page)
    assert "vivavoce pausa" not in _bubbles(page)


def test_the_wake_word_split_into_two_words_still_fires(page, web):
    # Not a corner case: over the 32 real recordings in
    # .sherpa-models/positives-human the recogniser wrote "viva voce" instead
    # of "vivavoce" in 6 of the 29 utterances it heard at all. Matching one
    # heard token per phrase token, a one-word phrase can never match two
    # words, so every one of those was dropped in silence — 100% detection
    # falls to 73% in a quiet room, 82% to 71% over music, purely on where a
    # recogniser chose to put a space.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)

    _say(page, "viva voce")
    _say(page, "viva voce pausa")   # cumulative, the way Chrome grows a phrase
    page.wait_for_function(
        "() => [...document.querySelectorAll('#log .bubble')]"
        "        .some(b => b.textContent === 'pausa')", timeout=5000)
    assert "pausa" in _bubbles(page)
    # The whole split phrase is stripped, not just the word that matched.
    assert "voce pausa" not in _bubbles(page)


def test_a_split_that_is_not_the_wake_word_is_still_ignored(page, web):
    # The guard on the rule above: gluing enough words together will
    # eventually contain the phrase, and that must not count as saying it.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)

    _say(page, "la viva della voce pausa")
    page.wait_for_timeout(1800)  # well past the 1s command debounce
    assert _bubbles(page) == []


def test_speech_without_the_wake_word_is_ignored(page, web):
    # The flip side of arming: a room talking near the microphone must not
    # have its conversation sent to the LMS as commands.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)

    _say(page, "passami il sale")
    page.wait_for_timeout(1800)  # well past the 1s command debounce
    assert _bubbles(page) == []
    assert "In ascolto" in page.eval_on_selector("#status", "el => el.textContent")


def test_the_question_is_answered_by_the_next_thing_said_only_once(page, web):
    # Arming is spent by the command it asked for: whatever is said after that
    # is ambient noise again, not a second command.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)

    _say(page, "vivavoce")
    page.wait_for_function(
        "() => document.getElementById('status').textContent.includes('Dimmi il comando')",
        timeout=3000)
    _say(page, "pausa")
    page.wait_for_function(
        "() => [...document.querySelectorAll('#log .bubble')]"
        "        .some(b => b.textContent === 'pausa')", timeout=5000)

    _wait_new_session(page)
    _say(page, "che bella giornata")
    page.wait_for_timeout(1800)
    assert "che bella giornata" not in _bubbles(page)


# --- "send right after the mic" and its coupling to wake mode --------------
#
# Hands-free listening whose transcript then waits in a box for a tap is not
# hands-free — you are across the room. So the toggle follows wake mode until
# the user says otherwise, and (unlike before) it remembers being said.

def _autosend(page):
    return page.eval_on_selector("#autosend", "el => el.checked")


def test_turning_on_wake_mode_turns_on_autosend(page, web):
    srv = web(license_mgr=_ProLicense())
    page.add_init_script(FAKE_CONTINUOUS_SPEECH)
    page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")
    page.eval_on_selector("#settings", "el => { el.open = true; }")

    assert _autosend(page) is False
    page.check("#wakemode")
    assert _autosend(page) is True
    page.uncheck("#wakemode")
    assert _autosend(page) is False


def test_an_explicit_autosend_choice_outranks_wake_mode(page, web):
    # Untick it once and it stays unticked, however wake mode is toggled.
    srv = web(license_mgr=_ProLicense())
    page.add_init_script(FAKE_CONTINUOUS_SPEECH)
    page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")
    page.eval_on_selector("#settings", "el => { el.open = true; }")

    page.check("#wakemode")
    page.uncheck("#autosend")  # the user has an opinion now
    page.uncheck("#wakemode")
    page.check("#wakemode")
    assert _autosend(page) is False

    # ...and it survives a reload, which it never used to: with nothing stored,
    # hands-free had to be re-armed by hand every time the app was opened.
    page.reload()
    page.wait_for_function("!!window.vivavoce")
    assert _autosend(page) is False
    assert page.eval_on_selector("#wakemode", "el => el.checked") is True


def test_autosend_off_leaves_the_wake_command_in_the_box(page, web):
    # The browser engine used to send unconditionally, so this checkbox did
    # nothing here while governing every other way of speaking.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)
    page.uncheck("#autosend")

    _say(page, "vivavoce pausa")
    page.wait_for_function(
        "() => document.getElementById('text').value === 'pausa'", timeout=5000)
    assert _bubbles(page) == [], "the command was sent despite auto-send being off"

    # The prompt has to outlive Chrome recycling the session, or the user is
    # told "listening…" while a transcript sits there waiting for them.
    _wait_new_session(page)
    status = page.eval_on_selector("#status", "el => el.textContent")
    assert "Controlla il testo" in status, f"prompt was clobbered: {status!r}"
    assert page.eval_on_selector("#text", "el => el.value") == "pausa"


def test_a_dead_sessions_error_does_not_overwrite_the_current_message(page, web):
    # One recogniser object is reused for every mode, so a late onerror carries
    # nothing saying which session it belongs to. Switching mode off tears the
    # live one down and settles the status line; the dying session then
    # reporting "aborted" would replace a correct message with an alarming one
    # about something the user has already left behind.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)
    dying = "window.__sr.live"

    page.uncheck("#wakemode")  # torn down on purpose; the status settles to idle
    settled = page.eval_on_selector("#status", "el => el.textContent")
    assert "Tocca il microfono" in settled, settled

    page.evaluate(f"{dying}.failLater('aborted', 10)")
    page.wait_for_timeout(300)
    assert page.eval_on_selector("#status", "el => el.textContent") == settled, (
        "an error from the session we killed replaced the current message")


def test_tap_to_talk_with_autosend_off_keeps_the_prompt(page, web):
    # Wake mode solved this with isAwaitingReview(); tap-to-talk never had the
    # equivalent, so handleManualFinal() wrote "check the text and press Send"
    # and the end of the capture immediately answered it with "tap the
    # microphone" — over a box silently waiting for Send.
    srv = web(license_mgr=_ProLicense())
    page.add_init_script(FAKE_CONTINUOUS_SPEECH)
    page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")
    page.eval_on_selector("#settings", "el => { el.open = true; }")
    assert _autosend(page) is False  # wake mode is off, so this follows it

    page.click("#mic")  # one tap-to-talk shot
    # Wait for onstart, not merely for the session object: it writes the
    # status line itself, and a fake that answers before it lands is testing
    # an order the real recogniser never produces.
    page.wait_for_function(
        "() => document.getElementById('mic').classList.contains('listening')",
        timeout=5000)
    _say(page, "pausa")
    page.wait_for_function(
        "() => document.getElementById('text').value === 'pausa'", timeout=5000)

    # The session then ends the way Chrome ends one, which is where the
    # prompt used to be overwritten.
    page.wait_for_function("() => !window.__sr.live._on", timeout=5000)
    page.wait_for_timeout(200)
    status = page.eval_on_selector("#status", "el => el.textContent")
    assert "Controlla il testo" in status, f"prompt was clobbered: {status!r}"
    assert _bubbles(page) == []


def test_a_longer_stray_after_the_command_does_not_swallow_it(page, web):
    # The stray-interim fallback compared candidates against the entry it had
    # already picked — the last one, which by construction has no wake word.
    # Its length became the bar to clear, and a stray is routinely longer than
    # the command it lands after (a television, a second person in the room),
    # so the command lost to it and was dropped without a word.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)

    page.evaluate("""window.__sr.live.sayAll([
        'vivavoce pausa',
        'e adesso le previsioni del tempo per tutto il nord ovest'])""")
    page.wait_for_function(
        "() => document.querySelectorAll('#log .bubble.you').length > 0",
        timeout=8000)
    assert "pausa" in _bubbles(page)
    assert "vivavoce pausa" not in _bubbles(page)


# --- the app must not hear itself --------------------------------------------
#
# Hands-free listening starts the recogniser and THEN says the art. 50(1)
# notice out loud (micUI -> speakAiNotice, miccapture.js). The notice used to
# open with "Vivavoce," — which is the default wake word — so the loudspeaker
# said the wake word into the live microphone, commandAfterWake() matched it,
# and the rest of the sentence went to the router as a command: one "Non ho
# capito" per page load, out of nowhere. The notice no longer carries the wake
# word, but that only fixes the phrase that ships; the wake word is a
# free-text field and read-back speaks whatever the server replied. The rule
# under test is the general one.

# `speaking` is a live browser property with no setter, so the test drives it
# through the prototype. speak() stays real: what is faked is the answer to
# "is sound coming out right now", which is the only thing tts.js reads.
FAKE_TTS_STATE = """
    window.__tts = { speaking: false };
    Object.defineProperty(SpeechSynthesis.prototype, 'speaking', {
      configurable: true, get: () => window.__tts.speaking });
    Object.defineProperty(SpeechSynthesis.prototype, 'pending', {
      configurable: true, get: () => false });
"""


def test_the_wake_word_from_the_loudspeaker_is_not_a_command(page, web):
    srv = web(license_mgr=_ProLicense())
    page.add_init_script(FAKE_TTS_STATE)
    _start_browser_wake(page, srv)

    page.evaluate("window.__tts.speaking = true")
    _say(page, "vivavoce pausa")
    page.wait_for_timeout(1800)  # well past the 1s command debounce
    assert _bubbles(page) == [], "the app took its own voice for a command"

    # And the room is heard again the moment the app stops talking.
    page.evaluate("window.__tts.speaking = false")
    page.wait_for_timeout(1000)  # ECHO_TAIL_MS
    _say(page, "vivavoce pausa")
    page.wait_for_function(
        "() => [...document.querySelectorAll('#log .bubble')]"
        "        .some(b => b.textContent === 'pausa')", timeout=5000)
    assert "pausa" in _bubbles(page)


def test_a_transcript_heard_while_speaking_is_not_replayed_afterwards(page, web):
    # Chrome's continuous `results` are CUMULATIVE for the session, and one
    # utterance arrives more than once — interim snapshots, then the final.
    # So merely returning early while the loudspeaker is going is not enough:
    # the very next event re-delivers the sentence the app spoke, now that it
    # has fallen silent, and it would be acted on then. What was heard through
    # the speaker has to stay ignored for the rest of the session.
    srv = web(license_mgr=_ProLicense())
    page.add_init_script(FAKE_TTS_STATE)
    _start_browser_wake(page, srv)

    page.evaluate("window.__tts.speaking = true")
    _say(page, "vivavoce pausa")
    session = page.evaluate("window.__sr.sessions")
    page.evaluate("window.__tts.speaking = false")
    page.wait_for_timeout(1000)  # ECHO_TAIL_MS: the app is silent again

    # The same transcript, re-delivered with nothing new said — a final event
    # after the interims, which is a thing that always happens.
    page.evaluate("window.__sr.live.sayAll([])")
    assert page.evaluate("window.__sr.sessions") == session, (
        "the session restarted, which resets the ignore mark and tests nothing")
    page.wait_for_timeout(1800)  # well past the 1s command debounce
    assert _bubbles(page) == [], "the sentence the app spoke was replayed as a command"


def test_a_speech_engine_stuck_speaking_does_not_deafen_the_microphone(page, web):
    # `speaking` has been known to stay true forever after a cancel, and
    # onstart/onend are not delivered everywhere (headless Chromium fires
    # neither). Either way, trusting the engine without a bound would leave
    # the wake word deaf for the rest of the page's life — the microphone
    # dead, the panel still saying "In ascolto". tts.js caps it at the longest
    # the utterances it submitted could possibly take.
    srv = web(license_mgr=_ProLicense())
    page.add_init_script(FAKE_TTS_STATE)
    _start_browser_wake(page, srv)

    page.evaluate("window.__tts.speaking = true")
    page.wait_for_function("() => !window.vivavoce.appIsSpeaking()", timeout=15000)


# --- stopping, and commands that were lost or doubled ------------------------

_LISTENING = ("() => document.getElementById('mic')"
              ".classList.contains('listening')")


def _status(page):
    return page.eval_on_selector("#status", "el => el.textContent")


def test_tapping_the_mic_to_stop_says_it_stopped(page, web):
    # Nobody told the page: the status line went on reading "In ascolto…" and
    # the button went on glowing over a recogniser that was off, so the next
    # natural tap — to switch it off, it says it is on — switched it back on.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)
    page.wait_for_function("() => window.__sr.live._open && window.__sr.live._on")
    page.wait_for_function(_LISTENING)

    page.click("#mic")
    page.wait_for_timeout(700)  # past the 350 ms after which a session reopens
    assert "Tocca il microfono" in _status(page)
    assert not page.evaluate(_LISTENING)
    assert not page.evaluate("window.__sr.live._on")


def test_a_stop_tapped_between_two_sessions_is_a_stop(page, web):
    # Chrome closes a silent session every few seconds and the page reopens it
    # a third of a second later: a tap in between found nothing running and
    # started listening again.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)
    # The tap is made from the page the moment the session ends, or the gap
    # would be over before a click from here arrived.
    page.evaluate("""() => {
        const rec = window.__sr.live, ended = rec.onend;
        rec.onend = () => { rec.onend = ended; ended();
                            document.getElementById('mic').click();
                            window.__tapped = window.__sr.sessions; };
    }""")
    page.wait_for_function("() => window.__tapped", timeout=5000)
    page.wait_for_timeout(700)
    assert page.evaluate("window.__sr.sessions === window.__tapped"), (
        "the stop was taken for a start")
    assert "Tocca il microfono" in _status(page)


def _slow_commands(page):
    """Hold every command until the test lets it go; the ones sent, in order."""
    page.evaluate("""() => {
        const real = window.fetch.bind(window);
        window.__sent = []; window.__held = [];
        window.fetch = (url, opts) => {
          if (!String(url).includes("/api/v1/command")) return real(url, opts);
          window.__sent.push(JSON.parse(opts.body).text);
          return new Promise((go) => window.__held.push(
            () => go(new Response(JSON.stringify({ ok: true, speech: "Fatto." })))));
        };
    }""")


def test_a_command_finalised_late_is_sent_once(page, web):
    # The debounce sends a second after the last word and closes the session,
    # which makes the recogniser finalise the same words once more: «prossima»
    # skipped two tracks.
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)
    _slow_commands(page)
    page.evaluate("window.__sr.lateFinal = true")
    _say(page, "vivavoce prossima")
    page.wait_for_function("() => window.__sent.length === 1", timeout=5000)
    page.evaluate("window.__held.shift()()")
    page.wait_for_timeout(1500)  # past the debounce a second one would wait out
    assert page.evaluate("window.__sent") == ["prossima"]

    # And only that session is done with: the next one is heard again.
    page.evaluate("window.__sr.lateFinal = false")
    _say(page, "vivavoce prossima")
    page.wait_for_function("() => window.__sent.length === 2", timeout=5000)


def test_a_spoken_command_during_another_keeps_its_words(page, web):
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)
    _slow_commands(page)
    _say(page, "vivavoce prossima")
    page.wait_for_function("() => window.__sent.length === 1", timeout=5000)
    _say(page, "vivavoce volume su")
    page.wait_for_function(
        "() => document.getElementById('text').value === 'volume su'", timeout=5000)
    assert "Sto ancora eseguendo" in _status(page)
    page.evaluate("window.__held.shift()()")
    page.wait_for_function("() => document.getElementById('status')"
                           ".textContent.includes('Controlla il testo')")
    assert page.evaluate("window.__sent") == ["prossima"]


def test_a_typed_command_during_another_is_not_lost(page, web):
    srv = web(license_mgr=_ProLicense())
    page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")
    _slow_commands(page)
    page.fill("#text", "metti Time")
    page.press("#text", "Enter")
    page.fill("#text", "volume su")
    page.press("#text", "Enter")     # the button is off, Enter never was

    assert page.input_value("#text") == "volume su"
    assert "Sto ancora eseguendo" in _status(page)
    assert page.evaluate("window.__sent") == ["metti Time"]

    page.evaluate("window.__held.shift()()")
    page.wait_for_function("() => !document.getElementById('send').disabled")
    assert page.input_value("#text") == "volume su"
    page.press("#text", "Enter")
    assert page.evaluate("window.__sent") == ["metti Time", "volume su"]
    assert page.input_value("#text") == ""


# The microphone looks the same with Pro and without: the wake-mode checkbox is
# what the licence's answer unlocks.
_UNLOCKED = ("() => !!window.vivavoce"
             " && !document.getElementById('wakemode').disabled")


def test_a_button_tapped_during_a_command_says_so_and_then_stops(page, web):
    srv = web(license_mgr=_ProLicense())
    page.goto(srv.url)
    page.wait_for_function(_UNLOCKED)  # /license answered: the status is settled
    _slow_commands(page)
    before = _status(page)
    page.evaluate("() => { window.vivavoce.send('pausa'); }")  # not awaited
    assert page.evaluate("window.vivavoce.send('riprendi')") is False
    assert "Sto ancora eseguendo" in _status(page)
    page.evaluate("window.__held.shift()()")
    page.wait_for_function("() => !document.getElementById('send').disabled")
    assert _status(page) == before


def test_a_late_license_answer_does_not_wipe_the_busy_notice(page, web):
    # The answer re-renders the page, the status line included. Landing just
    # after the tap, it put "tap the microphone" over the reason the tap did
    # nothing — and an older status came back when the command ended.
    srv = web(license_mgr=_ProLicense())
    held = []
    page.route("**/license*", lambda route: held.append(route))
    page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")
    _slow_commands(page)
    page.evaluate("() => { window.vivavoce.send('pausa'); }")  # not awaited
    assert page.evaluate("window.vivavoce.send('riprendi')") is False
    assert held
    for route in held:
        route.continue_()
    page.wait_for_function(_UNLOCKED)
    assert "Sto ancora eseguendo" in _status(page)

    page.evaluate("window.__held.shift()()")
    page.wait_for_function("() => !document.getElementById('send').disabled")
    assert "Tocca il microfono" in _status(page)


def test_the_busy_notice_follows_a_language_change(page, web):
    srv = web(license_mgr=_ProLicense())
    page.goto(srv.url)
    page.wait_for_function(_UNLOCKED)
    _slow_commands(page)
    page.evaluate("() => { window.vivavoce.send('pausa'); }")  # not awaited
    page.evaluate("window.vivavoce.send('riprendi')")
    page.evaluate("localStorage.setItem('reclang', 'en'); window.vivavoce.applyUI()")
    assert "Still working" in _status(page)
    page.evaluate("window.__held.shift()()")
    page.wait_for_function("() => !document.getElementById('send').disabled")
    assert "Still working" not in _status(page)
