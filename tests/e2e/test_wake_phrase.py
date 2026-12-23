"""Which wake phrase is really being listened for, as the page tells it.

The house has one phrase, held by the server. A device can end up with another
— the server refused it, or was never told — and then two engines answer to
two different words. Whoever is standing there has to be able to see which.
"""

import appdata

from .test_wakeword_flow import (FakeDetector, FakeSessions, _ProLicense,
                                 _start_server_wake)


class PhraseSessions(FakeSessions):
    """The server engine, down to the parts that concern the phrase."""

    def __init__(self, phrase="vivavoce", unknown=(), check_error=None):
        super().__init__()
        self.phrase, self.unknown = phrase, unknown
        self.check_error = check_error

    def out_of_vocabulary(self, phrase):
        if self.check_error:
            raise self.check_error
        return [w for w in phrase.split() if w in self.unknown]

    def unheard_words(self, phrase):
        return [w for w in phrase.split() if w in self.unknown]

    def set_phrase(self, phrase):
        self.phrase = phrase

    def get_or_create(self, client_id):
        super().get_or_create(client_id)
        detector = FakeDetector()
        detector.phrase = self.phrase
        return detector


def _serve(web, tmp_path, sessions, chosen="vivavoce"):
    store = appdata.WakePhraseStore(str(tmp_path))
    if chosen:
        store.set(chosen)
    return store, web(license_mgr=_ProLicense(), wakeword_sessions=sessions,
                      wake_phrase_store=store)


def _open(page, srv):
    with page.expect_response("**/wakeword/phrase"):
        page.goto(srv.url)
    page.wait_for_function("!!window.vivavoce")


def _type(page, phrase):
    page.eval_on_selector("#settings", "el => { el.open = true; }")
    if not page.is_checked("#wakemode"):
        page.check("#wakemode")
    page.fill("#wakeword", phrase)


def _wait_message(page, *words):
    page.wait_for_function(
        """words => { const t = document.getElementById('wakewordmsg').textContent;
                      return words.every((w) => t.includes(w)); }""",
        arg=list(words), timeout=5000)


def _text(page, selector):
    return page.eval_on_selector(selector, "el => el.textContent")


def test_a_refused_phrase_is_kept_and_both_phrases_are_named(
        page, web, tmp_path):
    store, srv = _serve(web, tmp_path, PhraseSessions(unknown=["zorblax"]))
    _open(page, srv)
    _type(page, "zorblax")
    _wait_message(page, "«zorblax»", "«vivavoce»")
    assert _text(page, "#wwlabel") == "zorblax"       # the browser engine
    assert _text(page, "#wwlabel_srv") == "vivavoce"  # the server one

    # The reload used to put the house's phrase back without a word.
    _open(page, srv)
    _wait_message(page, "«zorblax»", "«vivavoce»")
    assert page.input_value("#wakeword") == "zorblax"
    assert _text(page, "#wwlabel_srv") == "vivavoce"
    assert store.get() == "vivavoce"


def test_a_phrase_that_never_reached_the_server_is_not_lost(
        page, web, tmp_path):
    store, srv = _serve(web, tmp_path, PhraseSessions())
    _open(page, srv)
    page.route("**/wakeword/phrase", lambda route: route.abort())
    _type(page, "ciao impianto")
    _wait_message(page, "il server non risponde", "«ciao impianto»")
    page.unroute("**/wakeword/phrase")
    _open(page, srv)
    _wait_message(page, "«ciao impianto»", "«vivavoce»")
    assert page.input_value("#wakeword") == "ciao impianto"
    assert store.get() == "vivavoce"      # said, not pushed behind anyone's back


def test_an_accepted_phrase_follows_the_house_afterwards(page, web, tmp_path):
    store, srv = _serve(web, tmp_path, PhraseSessions(unknown=["zorblax"]))
    _open(page, srv)
    _type(page, "zorblax")
    _wait_message(page, "«zorblax»")
    page.fill("#wakeword", "ciao impianto")
    _wait_message(page, "salvata per tutta la casa")
    assert store.get() == "ciao impianto"
    store.set("buongiorno casa")          # another device
    _open(page, srv)
    page.wait_for_function(
        "document.getElementById('wakeword').value === 'buongiorno casa'",
        timeout=5000)
    assert _text(page, "#wakewordmsg") == ""


def test_an_unverified_phrase_is_the_one_the_server_hears(page, web, tmp_path):
    sessions = PhraseSessions(check_error=RuntimeError("fd 2"))
    store, srv = _serve(web, tmp_path, sessions)
    _open(page, srv)
    _type(page, "ciao impianto")
    _wait_message(page, "non confrontata")
    assert store.get() == sessions.phrase == "ciao impianto"


def test_the_status_line_names_the_phrase_the_server_is_listening_for(
        page_with_fake_mic, web, tmp_path):
    page = page_with_fake_mic
    sessions = PhraseSessions(unknown=["zorblax"])
    _store, srv = _serve(web, tmp_path, sessions)
    _start_server_wake(page, srv)
    says = """w => document.getElementById('status').textContent.includes(w)"""
    page.wait_for_function(says, arg="vivavoce", timeout=5000)
    page.fill("#wakeword", "zorblax")
    _wait_message(page, "«zorblax»", "«vivavoce»")
    assert "vivavoce" in _text(page, "#status")

    # Another device changes the house's phrase while this one listens.
    sessions.set_phrase("buongiorno casa")
    page.wait_for_function(says, arg="buongiorno casa", timeout=5000)
    assert _text(page, "#wwlabel_srv") == "buongiorno casa"
    assert page.input_value("#wakeword") == "zorblax"


def test_a_phrase_the_server_cannot_hear_is_never_shown_as_listened_for(
        page_with_fake_mic, web, tmp_path):
    # Saved before Pro was activated, when nothing checked it.
    page = page_with_fake_mic
    sessions = PhraseSessions("zorblax", unknown=["zorblax"])
    _store, srv = _serve(web, tmp_path, sessions, chosen="zorblax")
    _start_server_wake(page, srv)
    says = """w => document.getElementById('status').textContent.includes(w)"""
    page.wait_for_function(says, arg="non ha la pronuncia", timeout=5000)
    page.evaluate("window.vivavoce.setLmsDown(true); window.vivavoce.setLmsDown(false)")
    assert "non ha la pronuncia" in _text(page, "#status")

    # Choosing a real one is enough: nobody has to tap the mic again.
    sessions.set_phrase("buongiorno casa")
    page.wait_for_function(says, arg="di' «buongiorno casa", timeout=5000)
