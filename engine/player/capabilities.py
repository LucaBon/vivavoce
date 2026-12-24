"""What a backend can do, declared — and the one question asked about it.

Out of ``protocols.py``, which is where the rest of the contract is and which
goes on re-exporting these three names: everybody imports them from there.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Any


@dataclass(frozen=True)
class Capabilities:
    """What a backend can actually do, declared rather than discovered.

    The engine asks before it offers. A speaker with no catalogue should
    answer «questo lettore non sa cercare» — a sentence the user can act on —
    rather than raise ``AttributeError`` three frames down and apologise with
    the generic "hi-fi not answering", which would be a lie.

    Declaring a capability is a promise that the matching methods exist:
    ``tests/test_player_protocol.py`` checks every backend against its own
    declaration, so the two cannot drift.
    """

    #: Free-text search over a catalogue (``search_tracks`` and friends).
    search: bool = False
    #: The ``local_*`` family: a library of files this system has indexed.
    local_library: bool = False
    #: Saved favourites and radio stations.
    favorites: bool = False
    #: Save what is playing among them (``favorites_add``). Apart from
    #: ``favorites``: reading a list and being allowed to change it are two
    #: different things.
    favorites_add: bool = False
    #: Browse the local library by genre / by year.
    genres: bool = False
    years: bool = False
    #: Playback keyed by a catalogue id rather than a URL
    #: (``play_browse_item`` and the ``*_local_*`` family).
    browse_items: bool = False
    #: Turn a catalogue id into URLs anybody can play (``stream_urls``).
    #: The pair to :attr:`browse_items`, and the difference is *who does the
    #: playing*: ``play_browse_item`` starts the record on the catalogue's own
    #: system, which is the wrong system whenever the catalogue and the
    #: speakers are not the same product. A backend declaring this one can be
    #: handed to a transport that has never heard of it.
    streamable: bool = False
    #: Several streaming services behind one system, switchable per request
    #: (``for_service`` / ``can_search`` / ``can_play`` /
    #: ``note_playback_failure`` / ``forget_playback_failure`` /
    #: ``note_playback_started`` / ``settle_pending`` /
    #: ``remember_silence_in`` / ``silent_services`` / ``installed_services``
    #: / ``known_services``).
    #:
    #: The last two answer different questions and the difference is
    #: load-bearing: ``known_services`` is every name this system recognises,
    #: so a name that is NOT in it is a typo; ``installed_services`` is the
    #: ones usable today. A service switched off is in the first and not the
    #: second, and refusing to start over one would be calling an outage a
    #: misspelling.
    services: bool = False
    #: A sleep timer the server itself owns.
    sleep_timer: bool = False
    #: Seek within the current track.
    seek: bool = False
    #: Shuffle the queue (``shuffle``), repeat a track or the queue
    #: (``repeat``), silence without stopping (``mute``).
    shuffle: bool = False
    repeat: bool = False
    mute: bool = False
    #: More than one player, addressable by id (``for_player`` / ``get_players``).
    multi_player: bool = False
    #: Cover art reachable from the status call.
    artwork: bool = False


#: Every capability true at once: what a client that declares nothing is
#: taken to mean. Built from the dataclass so a field added above is covered
#: without a second list to forget.
EVERYTHING = Capabilities(**{f.name: True for f in fields(Capabilities)})


def supports(client: Any, capability: str) -> bool:
    """Whether ``client`` says it can do ``capability``.

    The other half of :class:`Capabilities`, which until now was declared and
    never read: the table said "the engine asks before it offers" and nothing
    asked, so a backend without a catalogue answered a search with
    ``AttributeError`` three frames down — reported as «l'impianto non
    risponde», which is a lie about a hi-fi that is answering fine.

    A client carrying no declaration is taken to do everything. The registry
    stamps the declaration onto every client it builds
    (:meth:`~player.registry.Backend.client`), so the ones without are the
    ones built by hand — a test, an embedder — and refusing what they never
    denied would turn a missing stamp into a missing feature.

    An unknown ``capability`` raises: it is a typo in this repo, not a
    property of somebody's hi-fi.
    """
    declared = getattr(client, "capabilities", None)
    if not isinstance(declared, Capabilities):
        declared = EVERYTHING
    return bool(getattr(declared, capability))
