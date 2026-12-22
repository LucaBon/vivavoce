"""``--api-token`` and the page: it has to ask, or every command is a 401."""

TOKEN = "s3cret; è"      # a cookie cannot hold this one as it is


def _answer(page, *answers):
    asked, left = [], list(answers)

    def reply(dialog):
        asked.append(dialog.message)
        answer = left.pop(0)
        dialog.accept(answer) if answer is not None else dialog.dismiss()

    page.on("dialog", reply)
    return asked


def _say(page, text):
    page.fill("#text", text)
    page.click("#send")
    page.wait_for_selector(".bubble.sys:not(.pending)")


def test_the_page_asks_once_and_the_command_goes_through(page, web, transport):
    page.goto(web(api_token=TOKEN).url)
    page.wait_for_function("!!window.vivavoce")
    asked = _answer(page, "wrong", TOKEN)
    _say(page, "pausa")
    assert ["pause", "1"] in transport.commands()
    assert len(asked) == 2                     # wrong, then right
    page.reload()
    page.wait_for_function("!!window.vivavoce")
    _say(page, "pausa")
    assert len(asked) == 2                     # remembered


def test_declining_says_what_is_missing(page, web, transport):
    page.goto(web(api_token=TOKEN).url)
    page.wait_for_function("!!window.vivavoce")
    _answer(page, None)
    _say(page, "pausa")
    assert "token" in page.inner_text(".bubble.sys")
    assert ["pause", "1"] not in transport.commands()


def test_the_material_panel_opens_with_the_token(page, web):
    page.goto(web(api_token=TOKEN).url)
    page.wait_for_function("!!window.vivavoce")
    _answer(page, TOKEN)
    page.click("#material")
    page.wait_for_selector("#browse:not([hidden])")
    assert page.frame_locator("#browseframe").locator("h1").inner_text() \
        == "Material"
