"""The status line says what the microphone is doing — after a detour too.

Every module used to write its own sentence over whatever was there, and
nothing remembered what had been covered. So each thing that redraws the line
for a reason of its own (the hi-fi going and coming back, a change of
language) left a sentence that was true of some other moment: "tap the
microphone and speak" over a microphone already listening, "transcribing…"
over a command carried out long before. The line is now derived from one state
(``static/js/micstatus.js``), and these are the detours.
"""

import re
from pathlib import Path

import pytest

from .test_browser_wakeword_flow import (FAKE_CONTINUOUS_SPEECH, _LISTENING,
                                         _ProLicense, _say, _slow_commands,
                                         _start_browser_wake, _status)

JS = Path(__file__).resolve().parents[2] / "localvoice" / "static" / "js"

_SAYS = "w => document.getElementById('status').textContent.includes(w)"


def _hifi_goes_and_comes_back(page):
    page.evaluate("window.vivavoce.setLmsDown(true)")
    assert "In ascolto" not in _status(page)      # said, while it lasts
    page.evaluate("window.vivavoce.setLmsDown(false)")


def _tap_to_talk(page, srv):
    page.add_init_script(FAKE_CONTINUOUS_SPEECH)
    page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")
    page.click("#mic")
    page.wait_for_function(_LISTENING, timeout=5000)


def test_the_hifi_coming_back_finds_the_browser_still_listening(page, web):
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)
    page.wait_for_function(_SAYS, arg="In ascolto", timeout=5000)
    _hifi_goes_and_comes_back(page)
    assert "vivavoce" in _status(page)


def test_the_hifi_coming_back_in_the_middle_of_a_command(page, web):
    srv = web(license_mgr=_ProLicense())
    _tap_to_talk(page, srv)
    # In one go: the fake session is short, and this is about what it says
    # while it is still open.
    said = page.evaluate("""() => {
        const line = () => document.getElementById('status').textContent;
        window.vivavoce.setLmsDown(true); const down = line();
        window.vivavoce.setLmsDown(false); return [down, line()]; }""")
    assert "server musicale" in said[0], said
    assert said[1].startswith("Ascolto"), said


def test_a_change_of_language_translates_what_is_being_said(page, web):
    srv = web(license_mgr=_ProLicense())
    _start_browser_wake(page, srv)
    page.wait_for_function(_SAYS, arg="In ascolto", timeout=5000)
    said = page.evaluate("""() => {
        const lang = document.getElementById('reclang');
        lang.value = 'en'; lang.dispatchEvent(new Event('change'));
        return [document.getElementById('status').textContent,
                document.getElementById('micstate').textContent]; }""")
    assert said[0].startswith("Listening") and "vivavoce" in said[0], said


def test_sending_what_was_to_be_checked_ends_the_request_to_check_it(page, web):
    srv = web(license_mgr=_ProLicense())
    _tap_to_talk(page, srv)
    _say(page, "pausa")
    page.wait_for_function(_SAYS, arg="Controlla il testo", timeout=5000)
    page.wait_for_function("() => !window.__sr.live._on", timeout=5000)
    page.click("#send")
    page.wait_for_function("() => !document.getElementById('send').disabled")
    assert page.input_value("#text") == ""
    assert "Controlla" not in _status(page)


def test_a_transcription_sent_by_itself_is_no_longer_being_transcribed(
        page_with_fake_mic, web):
    from .test_mic_network_error import _FakeTranscriber
    page = page_with_fake_mic
    srv = web(license_mgr=_ProLicense(), transcriber=_FakeTranscriber())
    page.add_init_script("""localStorage.setItem('reclang', 'it');
        localStorage.setItem('pro_hint', '1');
        localStorage.setItem('localasr', '1');
        localStorage.setItem('autosend', '1');""")
    page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")
    page.wait_for_function(
        "document.getElementById('localasrrow').style.display !== 'none'")
    page.click("#mic")
    page.wait_for_function(_LISTENING)
    page.click("#mic")
    page.wait_for_selector(".bubble.sys:not(.pending)", timeout=5000)
    assert "rascri" not in _status(page)


def test_the_busy_notice_gives_way_to_what_is_true_when_it_ends(page, web):
    # The licence may still be on its way: hence the wait at the end.
    # Asked for while the hi-fi is away; by the time it is over, it is back.
    srv = web(license_mgr=_ProLicense())
    page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")
    _slow_commands(page)
    page.evaluate("""() => { window.vivavoce.setLmsDown(true);
        window.vivavoce.send('pausa'); window.vivavoce.send('avanti'); }""")
    page.wait_for_function(_SAYS, arg="comando precedente", timeout=5000)
    page.evaluate("window.vivavoce.setLmsDown(false)")
    assert "comando precedente" in _status(page)
    page.evaluate("window.__held[0]()")
    page.wait_for_function("() => !document.getElementById('send').disabled")
    page.wait_for_function(_SAYS, arg="Tocca il microfono", timeout=3000)


@pytest.mark.parametrize("what, written", [
    ("the status line", r"""\(["']#?status["']\)"""),
    ("the caption under the button", r"""\(["']#?micstate["']\)"""),
    ("the button's light", r"""classList\.\w+\(["']listening["']"""),
])
def test_one_module_writes_what_the_microphone_shows(what, written):
    touching = {js.name for js in JS.glob("*.js")
                if re.search(written, js.read_text(encoding="utf-8"))}
    assert touching == {"micstatus.js"}, f"{what} belongs to micstatus.js"
