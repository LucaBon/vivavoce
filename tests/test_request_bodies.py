"""Where one request ends and the next begins.

A body nobody read used to be parsed as the next request on the same
keep-alive connection. Raw sockets, because an HTTP client hides it.
"""

import http.client
import socket

import pytest
from conftest import ELSEWHERE_MATERIAL_URL

SMUGGLED = b"GET /tls HTTP/1.1\r\nHost: localhost\r\n\r\n"


def _exchange(srv, raw, expected):
    """Send ``raw`` and read ``expected`` replies, or up to the close."""
    host, port = srv.url[len("http://"):].split(":")
    replies = []
    with socket.create_connection((host, int(port)), timeout=5) as sock:
        sock.sendall(raw)
        sock.settimeout(2)
        stream = sock.makefile("rb")
        while True:
            try:
                line = stream.readline()
            except (socket.timeout, ConnectionError):
                break
            if not line:
                break
            length = 0
            while True:
                header = stream.readline()
                if header in (b"\r\n", b""):
                    break
                if header.lower().startswith(b"content-length:"):
                    length = int(header.split(b":")[1])
            replies.append((int(line.split()[1]), stream.read(length)))
            if len(replies) > expected:
                break
    return replies


def _request(method, path, *headers, body=b""):
    lines = [f"{method} {path} HTTP/1.1", "Host: localhost", *headers]
    return "\r\n".join(lines).encode() + b"\r\n\r\n" + body


# Closes behind itself, so that "and nothing after it" is an end, not a wait.
NEXT = _request("GET", "/setup", "Connection: close")


@pytest.mark.parametrize("method,path,extra", [
    ("POST", "/nope", ()),                                # no such route
    ("POST", "/nope", ("Sec-Fetch-Site: cross-site",)),   # refused by origin
    ("POST", "/command", ("Content-Type: text/plain",)),  # refused by type
    ("POST", "/kidsafe", ("Content-Type: application/json",)),  # no kid-safe
    ("POST", "/license", ("Content-Type: application/json",)),
    ("POST", "/wakeword/stop", ()),                       # takes no body
    ("POST", "/transcribe", ()),                          # no engine
    ("GET", "/tls", ()),                                  # a GET with a body
    ("GET", "/nope", ()),
    ("GET", "/static/nope.js", ()),
])
def test_an_unread_body_does_not_become_the_next_request(
        live_server, method, path, extra):
    srv = live_server(material_url=ELSEWHERE_MATERIAL_URL)
    raw = _request(method, path, f"Content-Length: {len(SMUGGLED)}", *extra,
                   body=SMUGGLED) + NEXT
    replies = _exchange(srv, raw, 2)
    assert len(replies) == 2, replies
    assert replies[1] == (200, b'{"app": true}')


@pytest.mark.parametrize("framing", [
    ("Transfer-Encoding: chunked",),
    ("Content-Length: abc",),
    ("Content-Length: -5",),
    ("Content-Length: 0", f"Content-Length: {len(SMUGGLED)}"),
    ("Transfer-Encoding: chunked", "Content-Length: 0")])
def test_a_body_of_unknown_length_closes_the_connection(live_server, framing):
    srv = live_server(material_url=ELSEWHERE_MATERIAL_URL)
    for method, path in (("POST", "/nope"), ("POST", "/wakeword/stop"),
                         ("GET", "/tls")):
        replies = _exchange(
            srv, _request(method, path, *framing, body=SMUGGLED), 1)
        assert len(replies) == 1, (method, path, replies)


def test_methods_the_app_does_not_have_close_the_connection(live_server):
    srv = live_server()
    for method in ("PUT", "DELETE", "PATCH", "OPTIONS"):
        replies = _exchange(srv, _request(
            method, "/tls", f"Content-Length: {len(SMUGGLED)}",
            body=SMUGGLED), 1)
        assert [code for code, _ in replies] == [501], method


@pytest.mark.parametrize("path", ["/nope", "/transcribe", "/player"])
def test_an_announced_gigabyte_is_not_waited_for(live_server, path):
    # Discarding has a ceiling: past it the refusal goes out at once and the
    # connection closes, instead of a thread reading for as long as it is fed.
    srv = live_server(material_url=ELSEWHERE_MATERIAL_URL)
    host, port = srv.url[len("http://"):].split(":")
    conn = http.client.HTTPConnection(host, int(port), timeout=5)
    conn.putrequest("POST", path)
    conn.putheader("Content-Type", "application/json")
    conn.putheader("Content-Length", str(1024 ** 3))
    conn.endheaders()
    reply = conn.getresponse()
    assert reply.status in (200, 404)
    assert reply.getheader("Connection") == "close"
    conn.close()
