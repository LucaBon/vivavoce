"""Request plumbing shared by every route: replies, bodies, and the
cross-site gate.

Split out of ``http_api.py``, which had grown past the 400-line ceiling the
repo sets itself (see ``tests/test_packaging.py``). The seam is the one
between *how a request is read and answered* and *what each route does*:
nothing here knows about players, licenses or the blocklist, and everything
here is what keeps the "never a 5xx" promise — a body that is bounded before
it is read, a Content-Length that can't raise, a refusal that still drains
the connection.

``RequestBase`` is a mixin over ``BaseHTTPRequestHandler``; ``http_api``
supplies the ``host_policy`` class attribute when it builds the handler.
"""

from __future__ import annotations

import contextlib
import json
import secrets
import socket
import ssl
import threading
from http.server import ThreadingHTTPServer

import webguard
from messages import DEFAULT_LANG, set_lang
from urllib.parse import unquote

# A spoken command is a few hundred bytes; the JSON routes take a body at all
# only to carry one. 64 KB is a wide margin and turns an upload bomb into a
# refusal instead of a buffer.
MAX_JSON_BYTES = 64 * 1024

# A LAN client that opens a connection and then goes quiet — or announces a
# Content-Length it never sends — used to pin a thread for good: there was no
# timeout anywhere, and the thread pool is unbounded (see server.py). Thirty
# seconds is far more than any real request here needs.
REQUEST_TIMEOUT = 30

# How much of a body nobody wanted is read and thrown away to keep the
# connection usable. Twice the largest body any route takes (audio_api's
# 15 MB), so a recording that came out too long still gets its answer; past
# it the connection is closed instead, and nobody reads an announced gigabyte.
MAX_DISCARD_BYTES = 32 * 1024 * 1024


def body_size(headers):
    """The length of a request's body, or ``None`` when it cannot be known.

    Chunked, not a plain number, or two lengths that disagree: whatever is
    guessed there, the bytes left over are read as the next request on the
    connection, so the caller has to close it.
    """
    if (headers.get("Transfer-Encoding") or "").strip():
        return None
    given = {value.strip() for value in headers.get_all("Content-Length") or ()}
    if not given:
        return 0
    value = given.pop()
    if given or not (value.isascii() and value.isdigit()) or len(value) > 18:
        return None
    return int(value)


def url_host(host: str) -> str:
    """``host`` as a URL spells it: an IPv6 address goes in brackets, and the
    ``%`` of its interface name is escaped."""
    return f"[{host.replace('%', '%25')}]" if ":" in host else host


#: Where the page keeps the ``--api-token`` a person typed into it (util.js).
#: A cookie and not a header, because the Material panel is an ``<iframe>``:
#: nothing can put a header on what a frame asks for.
TOKEN_COOKIE = "vivavoce_token"


def split_token_cookie(header: str):
    """``(our token, the other cookies)`` out of a ``Cookie`` header."""
    given, others = "", []
    for part in (header or "").split(";"):
        name, _, value = part.strip().partition("=")
        if name == TOKEN_COOKIE:
            given = unquote(value)
        elif name:
            others.append(part.strip())
    return given, "; ".join(others)


#: Sent with every page a person looks at (the app, the setup page). Another
#: site framing them is clickjacking with a twist this server cannot see: the
#: clicks come from inside the frame, so they arrive ``Sec-Fetch-Site:
#: same-origin`` and pass the cross-site guard. ``'self'`` keeps the one frame
#: that is meant to exist — Material Skin, served from this same origin.
PAGE_HEADERS = (
    ("Content-Security-Policy", "frame-ancestors 'self'"),
    ("X-Frame-Options", "SAMEORIGIN"),
)


class RequestBase:
    """Reply helpers, guarded body reads, and the cross-site refusal."""

    # HTTP/1.1, so a browser reuses one connection instead of paying a fresh
    # TCP+TLS handshake per request. The wake word streams ~12 chunks a second
    # per phone; on a Pi those handshakes cost more CPU than the detection did.
    # Every response this app sends carries a Content-Length, which is what
    # makes keep-alive safe here.
    protocol_version = "HTTP/1.1"
    # socketserver applies this to the connection socket: a half-open or
    # silent client releases its thread instead of holding it forever.
    timeout = REQUEST_TIMEOUT

    def handle_one_request(self):
        """One request, starting from the default language.

        ``messages.set_lang`` is per execution context, so it does not leak
        between connections — but HTTP/1.1 keep-alive serves several requests
        on one thread, and a route that produces text without setting the
        language inherited the previous request's. Behind a reverse proxy that
        reuses connections (the Home Assistant ingress) the previous request
        may be somebody else's, so the reset is here rather than in the routes
        that happen to need it today.
        """
        set_lang(DEFAULT_LANG)
        self._unread = 0
        super().handle_one_request()

    #: Bytes of the current request's body still on the connection; ``None``
    #: when there is no telling how many (see :func:`body_size`).
    _unread = 0

    def parse_request(self):
        ok = super().parse_request()
        if ok:
            self._unread = body_size(self.headers)
        return ok

    def read_body(self, length: int) -> bytes:
        """``length`` bytes of the body. Routes read through here and not from
        ``rfile``, so that what they leave behind is known."""
        data = self.rfile.read(length)
        if self._unread:
            self._unread -= len(data)
        return data

    def end_headers(self):
        """Settle the body before answering: discard it, or say goodbye.

        Here because every reply passes through, refusals included. A body
        left unread is parsed as the next request on a keep-alive connection,
        and a route that has no use for one has no reason to remember that.
        """
        if self._unread and self._unread <= MAX_DISCARD_BYTES:
            while self._unread and self.read_body(min(self._unread, 65536)):
                pass
        if self._unread != 0 and not self.close_connection:
            self.send_header("Connection", "close")  # sets close_connection
        super().end_headers()

    # Set by make_handler: which Host values this server acts on.
    host_policy = None

    def _send(self, code, body, ctype="application/json", headers=()):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def _query_params(self) -> dict:
        """The request's query string, parsed once (``?a=1&b=2`` ->
        ``{"a": ["1"], "b": ["2"]}``)."""
        from urllib.parse import parse_qs, urlparse
        return parse_qs(urlparse(self.path).query)

    def content_length(self, cap=None) -> int:
        """The declared body length, sanitised.

        A missing, negative or non-numeric ``Content-Length`` reads as 0 —
        and so does a chunked body, which has no length to declare —
        rather than raising: ``int("abc")`` used to escape uncaught and
        drop the connection with no response at all, which is exactly the
        5xx-shaped failure this module promises never to produce. A
        ``cap`` clamps the value, so an announced gigabyte is read as at
        most ``cap`` bytes.
        """
        length = body_size(self.headers) or 0
        return min(length, cap) if cap is not None else length

    def _read_json_object(self) -> dict:
        """The POST body as a JSON object, or ``{}`` on anything else —
        absent body, malformed JSON, *or* valid JSON that isn't an
        object (``null``, a number, a list, a bare string). That last
        case is not a ``ValueError``: ``json.loads`` happily returns it,
        and a bare ``.get()`` on it would raise ``AttributeError`` —
        uncaught, that drops the connection with no response, breaking
        this module's own "never a 5xx" guarantee.

        Bounded at MAX_JSON_BYTES: past it nothing is read here, and
        ``end_headers`` disposes of the body.
        """
        length = self.content_length()
        if length > MAX_JSON_BYTES:
            return {}
        raw = self.read_body(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}
        return payload if isinstance(payload, dict) else {}

    # -- cross-site protection -----------------------------------------
    # There is no auth here by design (LAN only, no accounts), which makes
    # every POST a CSRF target: any page open on a phone on the same
    # network could fire /player (volume 100), /command, or /kidsafe
    # "enable" with a PIN of its own choosing — locking the parent out of
    # the feature meant to protect their child. Three cheap checks close
    # it; see webguard.py for what each one is for.
    #: Optional shared secret, from ``--api-token`` / ``VIVAVOCE_API_TOKEN``.
    #: Empty — the default — asks for nothing, which is the LAN-only design.
    #: Set, it is demanded on the two surfaces a program rather than a person
    #: uses: ``/api/v1`` and the proxy. It is what an operator who deliberately
    #: exposes this server has instead of the peer check below.
    api_token = ""

    def _reject_cross_site(self) -> bool:
        """True (and a 403 already sent) when this request must not act."""
        reason = webguard.cross_site_reason(
            self.headers, self.host_policy,
            require_json=self.path.split("?", 1)[0] in webguard.JSON_ROUTES)
        if reason is None:
            return False
        self._send(403, json.dumps({"ok": False, "error": reason}))
        return True

    def _reject_untokened(self) -> bool:
        """True (and a 401 already sent) when a token is asked for and wrong.

        ``Authorization: Bearer <token>`` from a program, the cookie from the
        page, compared in constant time. No token configured means no question
        asked — the server is then exactly as open as it has always been on a
        LAN.
        """
        if not self.api_token:
            return False
        sent = self.headers.get("Authorization") or ""
        prefix = "Bearer "
        bearer = sent[len(prefix):] if sent.startswith(prefix) else ""
        cookie, _ = split_token_cookie(self.headers.get("Cookie") or "")
        for given in (bearer, cookie):
            if secrets.compare_digest(given.encode("utf-8", "replace"),
                                      self.api_token.encode("utf-8")):
                return False
        # The header tells our refusal from the music server's own 401, which
        # arrives through the same proxy and wants a different password.
        self._send(401, json.dumps({"ok": False, "error": "unauthorized"}),
                   headers=(("X-Vivavoce-Token", "required"),))
        return True

    def _reject_bad_host(self) -> bool:
        """True (and a 403 already sent) when this is not a Host we answer to.

        The Host allow-list on its own — the one check above that applies
        to reading rather than acting. The other two are about where a request
        was *sent from*, and cannot apply here: a top-level navigation carries
        no Origin and reports Sec-Fetch-Site: cross-site whenever it came from
        a link, so refusing on those would refuse ordinary browsing.

        DNS rebinding is different, and it is the reason this exists: the
        attacker's own name resolves to this LAN address, so their page is
        same-origin with us and CAN read what it asks for. Nothing but the
        Host tells the two apart.
        """
        if self.host_policy.allows(self.headers.get("Host") or ""):
            return False
        self._send(403, json.dumps({"ok": False, "error": "bad_host"}))
        return True


# How many connections may be open at once. ThreadingHTTPServer spawns one
# thread per connection with no ceiling: a client opening connections and
# going quiet used to grow that without limit (each thread also had no socket
# timeout — see REQUEST_TIMEOUT above).
#
# The number counts CONNECTIONS, not requests: with keep-alive on, a browser
# holds several open per origin and each occupies its thread until it goes
# idle for REQUEST_TIMEOUT. 128 is therefore roughly twenty devices at once,
# which no household reaches, while still being a ceiling — the point is that
# an attacker cannot make it unbounded, not that it is small.
MAX_CONCURRENT_REQUESTS = 128


class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer with a ceiling on concurrent request threads.

    Over the ceiling the connection is closed rather than queued: this is a
    LAN app talking to a browser that will retry, and a queue that grows is
    the same unbounded resource by another name.
    """

    max_workers = MAX_CONCURRENT_REQUESTS

    #: Whether a connection from outside the household is served at all.
    #: False — the default — refuses it before a byte is read: every check in
    #: ``webguard`` asks which *page* sent the request, and a forwarded port
    #: makes a scanner look exactly like the phone on the sofa. An operator
    #: who means to expose this says so (``--allow-public-peers``), and then
    #: has ``--api-token`` to put in front of it.
    allow_public_peers = False

    def __init__(self, server_address, *args, **kwargs):
        self._slots = threading.BoundedSemaphore(self.max_workers)
        self._said_refused = False
        # socketserver fixes the family per class, at IPv4: an IPv6 address
        # handed to it died in a gaierror before anything was served. The
        # lookup and not the bare address, because a link-local one carries
        # its interface in the rest of the tuple.
        host, port = server_address[:2]
        if ":" in host:
            self.address_family = socket.AF_INET6
            server_address = socket.getaddrinfo(
                host, port, socket.AF_INET6, socket.SOCK_STREAM)[0][4]
        super().__init__(server_address, *args, **kwargs)

    def server_bind(self):
        # "::" is every interface, IPv4 ones included — which is what the
        # printed addresses are. Windows and some Linux setups default to IPv6
        # alone. For a single address the option means nothing.
        if self.address_family == socket.AF_INET6:
            with contextlib.suppress(AttributeError, OSError):
                self.socket.setsockopt(socket.IPPROTO_IPV6,
                                       socket.IPV6_V6ONLY, 0)
        super().server_bind()

    def verify_request(self, request, client_address) -> bool:
        """Refuse a connection from outside the house before it is served.

        Here rather than in a route because it is true of every route — the
        static files and the reverse proxy included — and because a
        connection is the thing that has an address: asking per request would
        be asking the same question of the same socket over and over.
        """
        if not super().verify_request(request, client_address):
            return False
        if self.allow_public_peers or webguard.peer_is_local(client_address[0]):
            return True
        if not self._said_refused:
            self._said_refused = True   # once: a scanner is not a log source
            print(f"Rifiutata una connessione da {client_address[0]}, che non "
                  "e' un indirizzo di questa casa. Se la porta e' esposta di "
                  "proposito serve --allow-public-peers, e allora anche "
                  "--api-token: vedi DEPLOY.md.")
        return False

    def process_request(self, request, client_address):
        # Acquire before the thread is spawned, release when its body ends
        # (process_request_thread below) — so the count tracks live handlers,
        # not connections accepted.
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()

    def handle_error(self, request, client_address):
        """A dropped connection is not an error worth a traceback.

        With keep-alive on (see RequestBase.protocol_version) the server holds
        connections open, so every phone that locks its screen or walks out of
        Wi-Fi range ends one abruptly — and the stdlib default prints a full
        stack trace for each, to a console this app otherwise keeps silent.

        Over HTTPS a failed handshake is the same kind of non-event: a browser
        sitting on the self-signed warning, a plain http:// typed at the TLS
        port, a LAN scanner. Those raise SSLError and mean nothing to the user.
        Anything else still gets reported.
        """
        import sys
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError,
                                          socket.timeout, ssl.SSLError)):
            return
        super().handle_error(request, client_address)
