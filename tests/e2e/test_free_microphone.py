"""Tap-to-talk is free; every other Pro feature is not.

The boundary, seen from the page: with the first-install window over and no
licence, a tap opens the browser's own recogniser and the phrase gets its
answer, while nothing that is Pro starts — not by a fallback, not by a setting
left over from the trial, not by a stale hint in localStorage. The managers
are real ones with their clock moved, and the server's own refusal is left in
place (tests/test_transcribe.py, tests/test_wakeword_web.py): what is asserted
here is that the page never gets as far as being refused.
"""

import pytest

from .test_browser_wakeword_flow import (FAKE_CONTINUOUS_SPEECH, _LISTENING,
                                         _say, _status)
from .test_mic_network_error import (FAKE_NETWORK_FAILURE, _FakeTranscriber,
                                     _FakeWakeSessions)
from .test_trial_window import DAY, OPENED, pro_on, pro_over, trial_at

NO_WEB_SPEECH = """
    delete window.SpeechRecognition;
    delete window.webkitSpeechRecognition;
    localStorage.setItem('reclang', 'it');
"""

# Everything a trial can leave behind in the browser.
LEFTOVERS = """
    for (const k of ['pro_hint', 'wakemode', 'serverwake', 'localasr', 'readback'])
      localStorage.setItem(k, '1');
    localStorage.setItem('autosend', '1');
    localStorage.setItem('player', 'aa:bb:cc:dd:ee:02');
"""

# What only the Pro engines do: open the microphone themselves, and call home.
SPY = """
    window.__opened = 0;
    if (navigator.mediaDevices) {
      const open = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
      navigator.mediaDevices.getUserMedia = (c) => { window.__opened++; return open(c); };
    }
"""


class _Engines:
    """A server with both engines installed, and the calls that reached it."""

    def __init__(self, page):
        self.transcriber, self.sessions = _FakeTranscriber(), _FakeWakeSessions()
        self.posts = []
        page.on("request", lambda r: self.posts.append(r.url)
                if "/transcribe" in r.url or "/wakeword/chunk" in r.url else None)

    def kwargs(self):
        return {"transcriber": self.transcriber,
                "wakeword_sessions": self.sessions}

    def assert_untouched(self, page):
        page.wait_for_timeout(600)  # past the hand-over, had there been one
        assert self.posts == []
        assert self.transcriber.calls == 0 and self.sessions.chunk_calls == 0
        assert page.evaluate("window.__opened") == 0


def _open(page, srv, *scripts):
    for script in (SPY,) + scripts:
        page.add_init_script(script)
    page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")


def _listening(page):
    return page.evaluate(_LISTENING)


@pytest.mark.parametrize("leftovers", ["", LEFTOVERS], ids=["clean", "leftovers"])
def test_a_tap_sends_the_phrase_and_gets_its_reply(
        page, web, tmp_path, transport, leftovers):
    engines = _Engines(page)
    srv = web(license_mgr=trial_at(tmp_path, day=15), **engines.kwargs())
    _open(page, srv, FAKE_CONTINUOUS_SPEECH,
          "localStorage.removeItem('pro_hint'); localStorage.setItem('autosend', '1');",
          leftovers)
    pro_over(page)
    page.click("#mic")
    page.wait_for_function(_LISTENING, timeout=5000)
    assert page.evaluate("window.__sr.live.continuous") is False
    _say(page, "pausa")
    reply = page.wait_for_selector("#log .bubble.sys:not(.pending)", timeout=5000)
    assert reply.inner_text() == "In pausa."
    assert ["pause", "1"] in transport.commands()
    # No upsell: neither instead of listening, nor under the answer.
    assert page.query_selector("#log .bubble.upsell") is None
    engines.assert_untouched(page)


def test_an_install_that_never_had_a_trial_has_the_microphone_too(page, web):
    # No licence manager answers {"pro": false} with no trial block at all.
    _open(page, web(), FAKE_CONTINUOUS_SPEECH,
          "localStorage.removeItem('pro_hint');")
    page.click("#mic")
    page.wait_for_function(_LISTENING, timeout=5000)


def test_everything_else_stays_closed(page, web, tmp_path):
    engines = _Engines(page)
    srv = web(license_mgr=trial_at(tmp_path, day=15), **engines.kwargs())
    _open(page, srv, FAKE_CONTINUOUS_SPEECH, LEFTOVERS)
    pro_over(page)
    page.wait_for_function(  # both engines are there, and offered as Pro
        "() => document.getElementById('localasrrow').style.display !== 'none'"
        " && document.getElementById('serverwakerow').style.display !== 'none'")
    page.eval_on_selector("#settings", "el => { el.open = true; }")
    for control in ("#wakemode", "#serverwake", "#localasr", "#readback"):
        assert page.is_disabled(control), control
        assert not page.is_checked(control), control

    # Rooms: a padlock, and a tap that explains instead of choosing.
    page.evaluate("""() => { window.vivavoce.setPlayersData([
        { id: 'aa:bb:cc:dd:ee:01', name: 'Salotto' },
        { id: 'aa:bb:cc:dd:ee:02', name: 'Cucina' }], 'aa:bb:cc:dd:ee:01');
        window.vivavoce.renderPlayers(); }""")
    assert page.is_visible("#playerlock")
    assert page.get_attribute("#player", "aria-disabled") == "true"
    assert page.input_value("#player") == "aa:bb:cc:dd:ee:01"  # not the saved one

    # And what the server is asked for directly, it refuses.
    for path in ("/transcribe?lang=it", "/wakeword/chunk?client=x"):
        assert page.evaluate("""p => fetch(p, { method: 'POST', body: 'AUDIO',
            headers: { 'Content-Type': 'application/octet-stream' } })
            .then(r => r.json()).then(d => d.error)""", path) == "pro_required"
    assert engines.transcriber.calls == 0 and engines.sessions.chunk_calls == 0


def test_the_server_wake_word_does_not_open_even_with_its_boxes_ticked(
        page_with_fake_mic, web, tmp_path):
    # The boxes are off and disabled without Pro; the engine must not depend
    # on that being the only thing in the way.
    page = page_with_fake_mic
    engines = _Engines(page)
    srv = web(license_mgr=trial_at(tmp_path, day=15), **engines.kwargs())
    _open(page, srv, FAKE_CONTINUOUS_SPEECH)
    pro_over(page)
    page.wait_for_function("() => document.getElementById('serverwakerow')"
                           ".style.display !== 'none'")
    page.evaluate("""() => { for (const id of ['wakemode', 'serverwake', 'localasr'])
        document.getElementById(id).checked = true;
        document.getElementById('mic').click(); }""")
    engines.assert_untouched(page)


def test_kid_safe_cannot_be_switched_on(page, web, tmp_path):
    from pro.kidsafe import KidSafe
    mgr = trial_at(tmp_path, day=15)
    kidsafe = KidSafe(str(tmp_path), mgr)
    _open(page, web(license_mgr=mgr, kidsafe=kidsafe), FAKE_CONTINUOUS_SPEECH)
    pro_over(page)
    page.eval_on_selector("#settings", "el => { el.open = true; }")
    page.wait_for_selector("#kspin", state="visible")
    page.fill("#kspin", "123456")
    page.click("#ksgo")
    page.wait_for_timeout(300)
    assert page.is_hidden("#kschip")
    assert page.evaluate("""() => fetch('/kidsafe', { method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ client: 'x', action: 'enable', pin: '123456' }) })
        .then(r => r.json()).then(d => d.error)""") == "pro_required"


# -- where the browser's recogniser is no use ----------------------------------

def test_edge_without_pro_says_so_and_starts_nothing(
        page_with_fake_mic, web, tmp_path):
    page = page_with_fake_mic
    engines = _Engines(page)
    srv = web(license_mgr=trial_at(tmp_path, day=15), **engines.kwargs())
    _open(page, srv, FAKE_NETWORK_FAILURE, LEFTOVERS)
    pro_over(page)
    page.click("#mic")
    page.wait_for_selector("#chromehint", state="visible")
    engines.assert_untouched(page)
    assert not _listening(page)
    assert "Chrome" in _status(page) and "servizio vocale" in _status(page)
    hint = page.inner_text("#chromehint")
    assert "non funziona qui" in hint and "Chrome" in hint and "casella" in hint
    # The Pro way out, named as such and only once on the whole screen.
    assert (hint + _status(page)).count("riconoscimento locale") == 1
    assert "Con Pro" in hint
    assert not page.is_checked("#localasr")


def test_firefox_without_pro_says_so_and_starts_nothing(
        page_with_fake_mic, web, tmp_path):
    page = page_with_fake_mic
    engines = _Engines(page)
    srv = web(license_mgr=trial_at(tmp_path, day=15), **engines.kwargs())
    _open(page, srv, NO_WEB_SPEECH, LEFTOVERS)
    pro_over(page)
    # Before any tap, although the server does have an engine: it is Pro.
    page.wait_for_function("() => document.getElementById('localasrrow')"
                           ".style.display !== 'none'")
    assert "non ha un riconoscimento vocale" in _status(page)
    page.click("#mic")
    page.wait_for_selector("#chromehint", state="visible")
    engines.assert_untouched(page)
    assert not _listening(page)
    hint = page.inner_text("#chromehint")
    assert "Chrome" in hint and "casella" in hint and "Con Pro" in hint
    assert "non ha un riconoscimento vocale" in _status(page)


def test_firefox_gets_its_microphone_with_pro_and_loses_it_after(
        page_with_fake_mic, web, tmp_path):
    page = page_with_fake_mic
    engines = _Engines(page)
    mgr = trial_at(tmp_path, day=14)
    _open(page, web(license_mgr=mgr, **engines.kwargs()), NO_WEB_SPEECH,
          "localStorage.setItem('autosend', '1');")
    page.wait_for_function("() => document.getElementById('status')"
                           ".textContent.includes('Tocca il microfono')")
    page.click("#mic")
    page.wait_for_function(_LISTENING, timeout=5000)
    page.click("#mic")
    page.wait_for_selector("#log .bubble.sys:not(.pending)", timeout=5000)
    assert engines.transcriber.calls == 1

    mgr.now = lambda: OPENED + 14 * DAY
    page.evaluate("window.vivavoce.refreshLicense()")
    page.wait_for_function("() => document.getElementById('status')"
                           ".textContent.includes('non ha un riconoscimento')")


# -- the day the trial ends ----------------------------------------------------

def _listening_for_the_wake_word(page):
    pro_on(page)
    page.eval_on_selector("#settings", "el => { el.open = true; }")
    page.check("#wakemode")
    page.wait_for_function("() => document.getElementById('status')"
                           ".textContent.includes('In ascolto')", timeout=8000)


def _tap_to_talk_works(page):
    page.wait_for_function("() => !(" + _LISTENING + ")()", timeout=5000)
    page.click("#mic")
    page.wait_for_function(_LISTENING, timeout=5000)
    assert page.evaluate("window.__sr.live.continuous") is False


def test_the_trial_ending_stops_the_browser_wake_word_not_the_mic(
        page, web, tmp_path):
    mgr = trial_at(tmp_path, day=14)
    # The page is never reloaded, and nobody asks: it finds out by itself.
    page.clock.install()
    _open(page, web(license_mgr=mgr), FAKE_CONTINUOUS_SPEECH)
    page.clock.run_for(1000)
    _listening_for_the_wake_word(page)
    mgr.now = lambda: OPENED + 14 * DAY
    page.clock.fast_forward(61 * 60 * 1000)
    page.wait_for_function("() => document.getElementById('status')"
                           ".textContent.includes('parola chiave si è spenta')")
    assert page.is_disabled("#wakemode") and not page.is_checked("#wakemode")
    sessions = page.evaluate("window.__sr.sessions")
    page.clock.run_for(3000)
    assert page.evaluate("window.__sr.sessions") == sessions, "it restarted"
    assert not _listening(page)
    _tap_to_talk_works(page)


def test_the_trial_ending_stops_the_server_wake_word_not_the_mic(
        page_with_fake_mic, web, tmp_path):
    # Here it is the server that says so first, by refusing the next chunk.
    page = page_with_fake_mic
    engines = _Engines(page)
    mgr = trial_at(tmp_path, day=14)
    _open(page, web(license_mgr=mgr, **engines.kwargs()), FAKE_CONTINUOUS_SPEECH,
          "localStorage.setItem('serverwake', '1');")
    page.wait_for_function("() => document.getElementById('serverwakerow')"
                           ".style.display !== 'none'")
    _listening_for_the_wake_word(page)
    mgr.now = lambda: OPENED + 14 * DAY
    page.wait_for_function("() => document.getElementById('status')"
                           ".textContent.includes('parola chiave si è spenta')",
                           timeout=8000)
    assert not page.is_checked("#wakemode")
    _tap_to_talk_works(page)
    asked = len(engines.posts)
    page.wait_for_timeout(1000)
    assert len(engines.posts) == asked


def test_the_first_visit_after_the_trial_says_the_wake_word_is_off(
        page, web, tmp_path):
    _open(page, web(license_mgr=trial_at(tmp_path, day=15)),
          FAKE_CONTINUOUS_SPEECH, "localStorage.setItem('wakemode', '1');")
    page.wait_for_function("() => document.getElementById('status')"
                           ".textContent.includes('parola chiave si è spenta')")
    _tap_to_talk_works(page)


# -- what must be as it was ----------------------------------------------------

def test_a_refused_permission_says_so_without_pro(page, web, tmp_path, mic_problem):
    _open(page, web(license_mgr=trial_at(tmp_path, day=15)),
          FAKE_CONTINUOUS_SPEECH)
    pro_over(page)
    page.click("#mic")
    page.wait_for_function(_LISTENING, timeout=5000)
    page.evaluate("window.__sr.live.onerror({ error: 'not-allowed' })")
    mic_problem.wait(page)
    assert "permesso" in _status(page)
    assert not _listening(page)


def test_plain_http_from_another_device_still_asks_for_https(
        page, http_elsewhere_web):
    # Loopback counts as secure for Chrome, 127.0.0.2 included; a phone on the
    # LAN is not on loopback.
    page.add_init_script(FAKE_CONTINUOUS_SPEECH + "Object.defineProperty("
                         "window, 'isSecureContext', { value: false });")
    page.goto(http_elsewhere_web)
    page.wait_for_function("!!window.vivavoce")
    page.wait_for_timeout(300)  # /license, /asr and /wakeword have answered
    assert "HTTPS" in _status(page)


def test_the_hifi_being_away_is_still_said_without_pro(page, web, tmp_path):
    _open(page, web(license_mgr=trial_at(tmp_path, day=15)),
          FAKE_CONTINUOUS_SPEECH)
    pro_over(page)
    page.evaluate("window.vivavoce.setLmsDown(true)")
    assert "server musicale" in _status(page)
    page.evaluate("window.vivavoce.setLmsDown(false)")
    assert "Tocca il microfono" in _status(page)


# -- where the voice goes ------------------------------------------------------

def test_the_page_says_where_the_voice_goes_without_pro(page, web, tmp_path):
    _open(page, web(license_mgr=trial_at(tmp_path, day=15)),
          FAKE_CONTINUOUS_SPEECH)
    pro_over(page)
    line = page.inner_text("#audionotice")
    assert page.is_visible("#audionotice")
    assert "Google" in line and "Apple" in line
    page.evaluate("localStorage.setItem('reclang', 'en'); window.vivavoce.applyUI()")
    assert page.inner_text("#audionotice").startswith("When you speak")


def test_a_browser_that_sends_no_voice_anywhere_does_not_say_it_does(
        page, web, tmp_path):
    _open(page, web(license_mgr=trial_at(tmp_path, day=15)), NO_WEB_SPEECH)
    pro_over(page)
    assert page.is_hidden("#audionotice")


def test_the_line_goes_only_while_the_voice_stays_at_home(
        page_with_fake_mic, web, tmp_path):
    page = page_with_fake_mic
    engines = _Engines(page)
    mgr = trial_at(tmp_path, day=14)
    _open(page, web(license_mgr=mgr, **engines.kwargs()), FAKE_CONTINUOUS_SPEECH)
    page.wait_for_function("""() => ['localasrrow', 'serverwakerow'].every(
        id => document.getElementById(id).style.display !== 'none')""")
    page.eval_on_selector("#settings", "el => { el.open = true; }")
    assert page.is_visible("#audionotice")
    page.check("#localasr")
    assert page.is_hidden("#audionotice")
    # Commands stay at home, but the browser listens for the wake word.
    page.check("#wakemode")
    assert page.is_visible("#audionotice")
    page.check("#serverwake")
    assert page.is_hidden("#audionotice")
    # Without Pro it is the browser's recogniser again.
    mgr.now = lambda: OPENED + 14 * DAY
    page.evaluate("window.vivavoce.refreshLicense()")
    page.wait_for_selector("#audionotice", state="visible")
