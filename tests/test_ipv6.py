"""``--host`` with an IPv6 address: listening, printing it, and accepting it."""

import http.client
import socket
import threading

import httpbase
import pytest
import setupserver
import webguard
from conftest import ELSEWHERE_MATERIAL_URL

JSON = {"Content-Type": "application/json"}


def _has_ipv6():
    if not socket.has_ipv6:
        return False
    try:
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as sock:
            sock.bind(("::1", 0))
        return True
    except OSError:
        return False


needs_ipv6 = pytest.mark.skipif(not _has_ipv6(), reason="no IPv6 here")


@pytest.fixture
def listen(lms):
    """The real app on whatever host the command line would name."""
    import server
    running = []

    def start(host, handler=None):
        handler = handler or server.make_handler(
            lms, ELSEWHERE_MATERIAL_URL, ["tidal"], "tidal")
        httpd = httpbase.BoundedThreadingHTTPServer((host, 0), handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        running.append(httpd)
        return httpd.server_address[1]
    yield start
    for httpd in running:
        httpd.shutdown()
        httpd.server_close()


def _ask(address, port, method="GET", path="/tls", body=None, headers=None):
    conn = http.client.HTTPConnection(address, port, timeout=5)
    try:
        conn.request(method, path, body, headers or {})
        return conn.getresponse().status
    finally:
        conn.close()


@needs_ipv6
def test_every_interface_means_ipv4_as_well(listen):
    # The addresses printed for "::" are this machine's IPv4 ones, so a
    # socket that took IPv6 alone would print a URL nothing answers.
    port = listen("::")
    assert _ask("::1", port) == 200
    assert _ask("127.0.0.1", port) == 200


@needs_ipv6
def test_the_page_can_act_from_an_ipv6_address(listen):
    port = listen("::1")
    assert _ask("::1", port, "POST", "/player", "{}", {
        **JSON, "Origin": f"http://[::1]:{port}"}) == 200
    assert _ask("::1", port, "POST", "/player", "{}", {
        **JSON, "Origin": f"http://[::2]:{port}"}) == 403


@needs_ipv6
def test_the_setup_page_listens_on_ipv6_too(listen):
    resolution = setupserver._Resolution("", lambda: "")
    port = listen("::", setupserver.make_setup_handler(resolution))
    assert _ask("::1", port, path="/") == 200
    assert _ask("::1", port, path="/setup?x=1") == 200


@pytest.mark.parametrize("host,shown", [
    ("::1", "[::1]"), ("fe80::1%eth0", "[fe80::1%25eth0]"),
    ("192.168.1.5", "192.168.1.5"), ("nas.local", "nas.local")])
def test_a_printed_address_is_one_a_browser_opens(host, shown):
    assert httpbase.url_host(host) == shown


def test_the_host_list_takes_ipv6_addresses_and_only_those():
    policy = webguard.HostPolicy()
    for good in ("[::1]:8730", "[::1]", "[fd00::5]:8730"):
        assert policy.allows(good), good
    for bad in ("[evil.example]:8730", "[::1].evil.example",
                "[::1]evil.example:8730", "[::1", "evil.example"):
        assert not policy.allows(bad), bad


def test_an_origin_that_is_not_an_address_is_refused_not_dropped(live_server):
    # urlsplit raises on an unclosed bracket, which ended the connection
    # with no reply at all.
    reply = live_server().try_post("/player", b"{}",
                                   headers={"Origin": "http://[::1"})
    assert reply.status == 403
