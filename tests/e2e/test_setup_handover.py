"""From the setup page to the app, in a real browser and on one port.

Only a browser shows this one: it reuses connections, and the setup server's
threads outlived it, so the page reloaded into itself about fifteen times a
second and never reached the app.
"""

import socket
import threading

import httpbase
import server
import setupserver

SALA = [{"playerid": "aa:bb", "name": "Sala", "connected": 1}]


def test_the_page_becomes_the_app_when_a_player_comes_on(
        page, lms, transport, monkeypatch):
    transport.responses["status"] = {"mode": "stop"}
    on = threading.Event()
    monkeypatch.setattr(setupserver, "prober_for", lambda *_a: (
        lambda _url: (True, SALA if on.is_set() else [])))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    bound, apps = threading.Event(), []

    def run():
        setupserver.serve_setup("127.0.0.1", port, "http://lms.local:9000",
                                lambda: "", interval=0.1,
                                announce=lambda _l: bound.set())
        handler = server.make_handler(
            lms, "http://other.local:9000/material/", ["tidal"], "tidal")
        apps.append(httpbase.BoundedThreadingHTTPServer(
            ("127.0.0.1", port), handler))
        apps[0].serve_forever()

    threading.Thread(target=run, daemon=True).start()
    assert bound.wait(5)
    navigations = []
    try:
        page.goto(f"http://127.0.0.1:{port}/")
        page.wait_for_selector("#what:not(:empty)")
        page.on("framenavigated", lambda f: navigations.append(1)
                if f == page.main_frame else None)
        on.set()
        page.wait_for_function("!!window.vivavoce", timeout=15000)
        assert len(navigations) == 1
    finally:
        on.set()
        if apps:
            apps[0].shutdown()
            apps[0].server_close()
