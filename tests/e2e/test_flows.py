"""The critical user flows, in a real browser.

Five journeys the backend suite cannot see (they live in the page's JS):
loading the page at all, the text-command round trip, tapping a "did you
mean" choice, activating a Pro license from settings, the now-playing panel,
and settings persistence across a reload. The LMS is the same fake transport
as everywhere else; the license server is an injected ``http_post``.
"""

import licensing

YES_ALBUMS = {"albums_loop": [{"id": 345, "album": "90125"},
                              {"id": 9, "album": "Fragile"}]}


def test_page_loads_with_all_modules(page, web):
    # The page dies as a unit if any ES module 404s or throws at import time;
    # the `page` fixture additionally asserts no uncaught JS errors.
    page.goto(web().url)
    page.wait_for_function("!!window.vivavoce")
    assert page.is_visible("#mic")
    assert page.is_visible("#text")
    # The server-injected services reached the source selector.
    values = page.eval_on_selector_all(
        "#source option", "opts => opts.map(o => o.value)")
    assert values == ["auto", "local", "tidal"]


def test_text_command_round_trip(page, web, transport):
    page.goto(web().url)
    page.fill("#text", "pausa")
    page.click("#send")
    reply = page.wait_for_selector("#log .bubble.sys:not(.pending)")
    assert reply.inner_text() == "In pausa."
    # The command really reached the (fake) LMS.
    assert ["pause", "1"] in transport.commands()


def test_did_you_mean_tap_plays_the_pick(page, web, transport):
    transport.responses["artists"] = {"artists_loop": [{"id": 1, "artist": "Yes"}]}
    transport.responses["albums"] = YES_ALBUMS
    page.goto(web().url)
    page.fill("#text", "quali album ho di Yes")
    page.click("#send")
    # The numbered list renders as tappable buttons under the reply.
    page.click("#log .choices .choice:has-text('2 · Fragile')")
    page.wait_for_function(
        "document.querySelectorAll('#log .bubble.sys:not(.pending)').length >= 2")
    assert ["playlistcontrol", "cmd:load", "album_id:9"] in transport.commands()


def test_license_activation_unlocks_pro_on_the_page(page, web, tmp_path):
    # A real LicenseManager on a temp dir; only the HTTP transport is fake.
    mgr = licensing.LicenseManager(
        str(tmp_path),
        http_post=lambda url, fields: (200, {"activated": True,
                                             "instance": {"id": "i-1"}}))
    page.goto(web(license_mgr=mgr).url)
    page.wait_for_function(
        "() => document.getElementById('prostatus').textContent.trim()")
    assert page.is_disabled("#wakemode")
    # First-ever visit auto-opens settings; force the state instead of
    # toggling the summary (a click would close it again).
    page.eval_on_selector("#settings", "el => { el.open = true; }")
    page.fill("#prokey", "TEST-KEY-1234-ABCD")
    page.click("#proact")
    # Activation flips the served state and the page applies it: wake word
    # available, licence line shows the masked key.
    page.wait_for_selector("#wakemode:not([disabled])", state="attached")
    assert "****ABCD" in page.inner_text("#prostatus")
    assert mgr.is_pro()


def test_nowplaying_panel_renders_the_track(page, web, transport):
    transport.responses["status"] = {
        "mode": "play", "time": 42.5,
        "playlist_loop": [{"title": "Time", "artist": "Pink Floyd",
                           "album": "The Dark Side of the Moon",
                           "coverid": "ab12cd", "duration": 421}],
    }
    page.goto(web().url)
    page.wait_for_selector("#np:not([hidden])")
    assert page.inner_text("#nptitle") == "Time"
    assert "Pink Floyd" in page.inner_text("#npsub")
    # The artwork goes through the server-side proxy, not the LMS directly.
    assert page.get_attribute("#npart", "src").startswith("/artwork?")
    # Named for what a press will do, like the icon: pause, while playing.
    assert page.get_attribute("#nptoggle", "aria-label") == "Pausa"
    assert page.evaluate(
        "window.vivavoce.renderNowPlaying({mode: 'pause', title: 'Time'}),"
        " document.getElementById('nptoggle').getAttribute('aria-label')") == "Riproduci"


def test_a_fixed_volume_turns_the_slider_off_and_says_why(page, web, transport):
    # Simulated: the two status fields were read in LMS's source, not off a
    # real player with a fixed output.
    status = {"mode": "play", "time": 1, "mixer volume": 100,
              "use_volume_control": 0,
              "playlist_loop": [{"title": "Time", "duration": 421}]}
    transport.responses["status"] = status
    page.goto(web().url)
    page.wait_for_selector("#npvolnote:not([hidden])")
    assert page.is_disabled("#npvol")
    assert "amplificatore" in page.inner_text("#npvolnote")
    assert page.get_attribute("#npvol", "aria-describedby") == "npvolnote"

    page.eval_on_selector("#settings", "el => { el.open = true; }")
    page.select_option("#reclang", "en")
    page.wait_for_function(
        "document.getElementById('npvolnote').textContent.includes('amplifier')")

    # Another player, or the setting changed: the slider comes back.
    status["use_volume_control"] = 1
    page.wait_for_function("!document.getElementById('npvol').disabled",
                           timeout=15000)
    assert not page.is_visible("#npvolnote")


def test_an_audiobook_shows_the_book_the_author_and_the_chapter(page, web,
                                                                transport):
    # Found on the hi-fi: the player knows only the file, so the panel showed
    # a chapter's tag cut short, and no book, author or picture. The server
    # sends the chapter as numbers; the words are the page's.
    class Books:
        def now_playing(self, client):
            return {"title": "Le favole di La Fontaine",
                    "author": "Jean de La Fontaine", "chapter": 3,
                    "chapters": 9, "chapter_title": "Il Castaldo", "cover": None}
    transport.responses["status"] = {
        "mode": "play", "time": 12,
        "playlist_loop": [{"title": "03 - Il Castaldo, il Cane", "duration": 222}]}
    page.goto(web(books=Books()).url)
    page.wait_for_selector("#np:not([hidden])")
    assert page.inner_text("#nptitle") == "Le favole di La Fontaine"
    assert page.inner_text("#npsub") == "Jean de La Fontaine"
    # A line of its own, number first: at the end of the author's line it was
    # the part a phone's width cut off (the hi-fi, 2026-09-25).
    assert page.inner_text("#npchap") == "Capitolo 3 di 9 · Il Castaldo"
    # Music has no chapter, and no empty line where it would go.
    page.evaluate("window.vivavoce.renderNowPlaying({mode: 'play', title: 'Time',"
                  " artist: 'Pink Floyd'})")
    assert page.is_hidden("#npchap")


def test_the_page_has_a_landmark_for_the_controls_and_one_for_the_rest(page, web):
    # Two places a screen reader can jump to: the microphone and the text box
    # (a named region), and everything that scrolls under them (main).
    page.goto(web().url)
    page.wait_for_function("!!window.vivavoce")
    assert page.get_by_role("region", name="Comandi").is_visible()
    assert page.get_by_role("main").is_visible()


def test_unmatched_phrase_offers_the_local_report(page, web):
    # A phrase the parser can't place gets a "report" button: tapping it saves
    # the report on-device and opens a pre-filled GitHub issue. The github.com
    # navigation is stubbed in-browser — no test touches the network.
    page.context.route("https://github.com/**",
                       lambda route: route.fulfill(status=200, body="stub"))
    page.goto(web().url)
    page.fill("#text", "xyzzy frobnicate")
    page.click("#send")
    btn = page.wait_for_selector("#log .choice:has-text('Segnala')")
    with page.expect_popup() as popup_info:
        btn.click()
    url = popup_info.value.url
    assert url.startswith("https://github.com/LucaBon/vivavoce/issues/new?")
    assert "xyzzy%20frobnicate" in url
    # Saved locally too, with the context the issue template carries.
    stored = page.evaluate(
        "JSON.parse(localStorage.getItem('vivavoce_reports'))")
    assert stored and stored[-1]["text"] == "xyzzy frobnicate"
    assert stored[-1]["lang"] == "it"


def test_settings_persist_across_reload(page, web):
    url = web().url
    page.goto(url)
    page.eval_on_selector("#settings", "el => { el.open = true; }")
    page.select_option("#source", "local")
    page.select_option("#reclang", "en")
    # The language switch re-renders the chrome immediately...
    page.wait_for_function("document.documentElement.lang === 'en'")
    assert "local voice control" in page.inner_text("h1")
    # ...and both choices survive a reload (localStorage).
    page.reload()
    page.wait_for_function("document.documentElement.lang === 'en'")
    assert page.input_value("#source") == "local"
    assert page.input_value("#reclang") == "en"


def test_the_reply_frame_is_voiced_in_the_language_it_is_written_in(page, web):
    """Read-back used to hand the frame to an Italian voice whatever the
    session's language was, so an English «Playing X by Y» was read out with
    an Italian accent on every word that was not the title. The frame's
    language now follows the server's reply language, which the page learns
    from the server rather than guessing.

    German is the case that cannot be papered over — the chrome around it is
    English, so neither the page language nor the UI language is the answer.
    """
    page.goto(web().url)
    assert page.evaluate("window.VIVAVOCE_CFG.langs") == [
        "de", "en", "es", "fr", "it"]
    page.eval_on_selector("#settings", "el => { el.open = true; }")
    for pick, expected in (("de", "de"), ("en", "en"), ("fr", "fr"),
                           ("es", "es"), ("it", "it")):
        page.select_option("#reclang", pick)
        # Every mic language the page offers now has a catalog behind it, so
        # every row here is an identity. Spanish was the last one that was
        # not, and French before it: the row that used to read ("es", "it")
        # is what shipping a language deletes.
        got = page.evaluate(
            "import('/static/js/i18n.js').then(m => m.replyLang())")
        assert got == expected, f"{pick} -> {got}"


def test_the_seek_bar_survives_the_track_ending_mid_drag(page, web, transport):
    # The drag reads npState on every pointer event and the poll can drop it
    # from under one — a track that ends, a failed fetch (which renders null),
    # a visibilitychange. The next pointermove threw TypeError, and so did
    # pointerup, aborting before it could put the bar and the captured
    # pointer back. The `page` fixture fails the test on any uncaught error;
    # the class assertion below covers what was left behind.
    transport.responses["status"] = {
        "mode": "play", "time": 42.5,
        "playlist_loop": [{"title": "Time", "artist": "Pink Floyd",
                           "duration": 421}],
    }
    page.goto(web().url)
    page.wait_for_selector("#np:not([hidden])")

    # The bar only takes a pointer once it knows the duration (.nodur is how
    # renderNpTime says it doesn't), and hover() rather than mouse.move() to
    # raw coordinates: this page grows after its first paint — artwork, the
    # licence panel, the certificate box — and a box measured before that
    # settles can point somewhere else entirely by the time the press lands.
    # hover() waits for the element to be stable and re-resolves it.
    seek = page.locator("#npseek")
    page.wait_for_selector("#npseek:not(.nodur)")
    box = seek.bounding_box()
    seek.hover(position={"x": box["width"] * 0.2, "y": box["height"] / 2})
    page.mouse.down()
    page.wait_for_selector("#npseek.drag")

    page.evaluate("window.vivavoce.renderNowPlaying(null)")
    # Straight at the element: once the card is hidden, hit-testing would
    # send a real mouse move somewhere else entirely, and the listener under
    # test is the one on the bar.
    page.eval_on_selector("#npseek", """el => {
        const r = el.getBoundingClientRect();
        el.dispatchEvent(new PointerEvent('pointermove', {
          bubbles: true, pointerId: 1,
          clientX: r.left + r.width * 0.6, clientY: r.top + r.height / 2 }));
    }""")
    page.mouse.up()

    assert page.eval_on_selector(
        "#npseek", "el => el.classList.contains('drag')") is False, (
        "the bar stayed stuck in its dragging state")
