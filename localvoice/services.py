"""Which streaming services this install offers, and whether a typed list
is legal for the music system in front of us.

Split out of ``server.py``, which the 400-line rule caught when two branches
grew it at once. The seam is real rather than arithmetic: everything in
``server.py`` is *start-up wiring* — find the hi-fi, build the client, open
the socket — and this is the one question in it that is not wiring but
**judgement about configuration**, asked of the backend rather than of a table
here. It is the config-time half of what ``sources.py`` does at request time.

**The question is asked more than once.** A music server that is still booting
answers for its players before its plugins have registered, so the list read at
start-up can be empty, or short, on a house that streams from three of them —
and it stayed that way until somebody restarted the app. :func:`watch` goes on
asking, in a thread of its own, and :class:`Offered` is the one list everybody
reads.
"""

from __future__ import annotations

import threading
from typing import Any, Iterable, List, Optional, Tuple

from player.errors import PlayerUnreachable

#: Seconds before asking again: after a server that did not answer, and right
#: after start-up. Each answer doubles the wait, up to :data:`ASK_AT_MOST` —
#: one small request every five minutes is how a plugin installed next month
#: turns up on its own.
ASK_AGAIN = 15.0
ASK_AT_MOST = 300.0


class Offered:
    """The streaming services on offer now, and which one is the default.

    It only grows. A service that leaves the server's list is one being
    restarted far more often than one uninstalled, and a request aimed at it
    is already answered for what it is (``SourceChoice._stream_name``).
    """

    def __init__(self, names: Iterable[str] = (), preferred: str = "") -> None:
        self.preferred = preferred
        # Replaced, never edited: whoever is reading it has a whole one.
        self.names: Tuple[str, ...] = tuple(names)

    @property
    def default(self) -> str:
        """Empty when nothing streams here: ``SourceChoice`` reads that as
        "no service to aim at" rather than aiming at a name nobody has."""
        names = self.names
        if self.preferred in names or not names:
            return self.preferred if names else ""
        return names[0]

    def add(self, names: Iterable[str]) -> List[str]:
        """Offer these too; the ones that were not there already."""
        new = [n for n in names if n not in self.names]
        if new:
            self.names += tuple(new)
        return new


def ask_again(client: Any, offered: Offered, wait: float) -> float:
    """One round of :func:`watch`: ask, take what is new, and return the
    seconds to wait before the next one."""
    try:
        # Not a sentence anyone is waiting on, so its failures must not count
        # toward the breaker that the next sentence would find open.
        with client.background():
            found = client.installed_services()
    except PlayerUnreachable:
        return ASK_AGAIN        # still off: be there when it comes back
    except Exception:           # it answered, and not with a list
        return min(wait * 2, ASK_AT_MOST)
    new = offered.add(found)
    if new:
        print(f"Servizi streaming rilevati: {', '.join(new)} "
              f"(ricarica la pagina per vederli nel selettore).")
    return min(wait * 2, ASK_AT_MOST)


def watch(client: Any, offered: Offered,
          stop: Optional[threading.Event] = None) -> threading.Thread:
    """Keep ``offered`` up to date until ``stop`` is set, in a daemon thread:
    no command ever waits for this question. Only for ``--services auto`` — a
    list typed by hand is the household's last word."""
    stop = stop or threading.Event()

    def loop() -> None:
        wait = ASK_AGAIN
        while not stop.wait(wait):
            wait = ask_again(client, offered, wait)

    thread = threading.Thread(target=loop, name="service-watch", daemon=True)
    thread.start()
    return thread


def explicit_services(client, backend, spec: str):
    """``(services, complaint)`` for a ``--services`` list typed by hand.

    Which names are legal is a fact about the music system in front of us and
    not about LMS. A MusicAssistant provider domain is whatever that server
    has been configured with, so holding one against the LMS table rejected a
    perfectly good provider before the app had started once — and printed the
    LMS list of alternatives while doing it, which is the wrong list twice.

    A backend that has no services to speak of, or that would not answer, is
    taken at its word instead of being argued with: this branch is the escape
    hatch for when the detection misbehaves (see ``--services`` in
    ``cli.py``), and an escape hatch that needs the detection to work is not
    one. So an unanswerable question validates nothing rather than refusing
    everything.
    """
    services = [s.strip().lower() for s in spec.split(",") if s.strip()]
    # ``None`` is "nobody could be asked", which is NOT the empty list and was
    # read as it: a MusicAssistant with no providers answers ``[]``, so the old
    # ``if known else []`` accepted ``--services tidal`` unvalidated.
    known = None
    if backend.capabilities.services:
        try:
            known = client.known_services()
        except Exception:
            # Detto ad alta voce: da qui un token sbagliato e un server
            # occupato si assomigliano, e prendere la lista per buona in
            # silenzio manda a cercare il guasto dalla parte sbagliata.
            print("Non sono riuscito a chiedere all'impianto quali servizi ha: "
                  "prendo --services come l'hai scritto.")
    if known is None:  # niente da validare: la lista vale com'è scritta
        return (services, "") if services else ([], _bad_services(spec))
    if not services or [s for s in services if s not in known]:
        return [], _bad_services(spec, known)
    return services, ""


def _bad_services(spec: str, known=()) -> str:
    available = f" (disponibili: {', '.join(known)})" if known else ""
    return f"--services non valido: {spec!r}{available}"
