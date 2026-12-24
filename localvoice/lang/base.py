"""The language-pack contract (and its one shared helper).

A *pack* is a module in this package that declares how one spoken language
maps onto the router's intents. The router owns all the logic (dispatch,
state, kid-safe, multi-room); a pack owns nothing but data:

``CODE``
    The BCP-47-ish language code the web client sends (``"it"``, ``"en"``).

``PATTERNS``
    Dict of compiled regexes, one entry per routing step (see ``it.py`` for
    the canonical key list — ``tests/test_english.py`` asserts key parity
    between languages). The ``service`` and ``service_suffix`` entries are
    **template strings**, not compiled regexes: the router expands ``{s}`` per
    streaming service with its ASR sound-alike pattern. They are one intent in
    two word orders — the service named before the request («da Qobuz metti
    X») or after it («metti X da Qobuz») — and a pack owes both, the way it
    owes ``local_prefix`` and ``local_suffix``. Being templates, they are the
    two patterns that cannot be built from the ``words_xx`` helpers: every
    brace in them would have to survive ``str.format``.

``NUM_WORDS`` / ``ORDINAL_WORDS``
    Spoken positions -> int ("tre"/"three", "seconda"/"second"). The router
    merges the tables of every registered pack, so a pick keeps working when
    the recogniser answers in the "wrong" language.

``MINUTE_WORDS``
    Spoken durations for the sleep timer, beyond the list positions
    ("trenta"/"thirty"). Merged like the number tables.

``MOOD_WORDS``
    Spoken tail -> mood key for a vague request ("rilassante"/"relaxing" ->
    ``relax``), resolved against the table in ``engine/moods.py``. Keys are
    written already normalized — lowercase, no accents, no apostrophes — and
    matched against the *whole* tail: a partial match is how a song title
    would become a mood. The pack also owns the two patterns that reach here,
    ``mood`` and ``mood_another``.

``DURATIONS``
    Tuple of ``(compiled_regex, spec)`` tried in order against the tail of a
    sleep command ("spegni tra <tail>"). ``spec`` is an int (fixed minutes),
    ``"hours"`` (group 1 is a number of hours), ``"minutes"`` or ``"seconds"``
    (group 1 is a number or a MINUTE_WORDS token).

``COURTESY``
    A :class:`Courtesy`: the words that belong to nothing in the sentence.
    Read by ``courtesy.py`` and by nothing else, so no pattern spells them.

Adding a language is adding one module with these names (plus its
message catalog in ``engine/catalogs/`` and a test suite modeled on
``tests/test_english.py``); the registry in ``__init__.py`` finds it by
itself. It also adds a module in ``engine/connectors/`` for the words that
join the parts of a request — «di X», «by X», «von X», «de X» — which belong
to one language each and to no other. All four of its tables are required,
because nothing is shared any more and an omitted one silently turns that
connector off for the language; the import says so, French explains there why
the package exists, and ``tests/test_connectors.py`` fails a pack that ships
without a module at all.

**A pack module holds the grammar; the word lists live beside it.** ``xx.py``
is ``PATTERNS`` and nothing else; ``moods_xx.py`` and ``numbers_xx.py`` hold
the five data tables of the contract above, ``words_xx.py`` holds the closed
sets those patterns are built from, and the pack re-exports them all so this
contract is unchanged. The seam is real and not bookkeeping: a regex encodes how a
language is *shaped*, a table only what it happens to *say*, the tables are
what ``parsing.py`` merges across every pack, and ``MOOD_WORDS`` is what
``engine/moods.py`` will one day read from generated data. It is also where
the growth is — the size guard in ``tests/test_packaging.py`` is what said so,
twice, when German went over the line on the strength of its vocabulary alone.
A module without ``CODE`` is invisible to the registry, so all six sit here
without being mistaken for packs — the same way this file does.

``spoken_xx.py`` is the seventh, and the one exception to "the pack holds the
grammar": the phrases for books and for jumping within a track
(``seek_fwd``, ``seek_back``, ``audiobook``), which ``__init__.py`` folds into
the pack's ``PATTERNS`` at import. ``transport_xx.py`` is folded in the same
way: the transport phrases that carry a play verb, and the volume by number; and so
is ``everyday_xx.py``: shuffle, repeat, mute, start over, favourites and help.
Every language owes one of each.
"""

from __future__ import annotations

import re
from typing import NamedTuple, Optional


class Courtesy(NamedTuple):
    """Alternations of «per favore» words, by where they come off."""

    #: At the end of a sentence, after anything.
    end: str
    #: At the start: the asking words only, never the thanks.
    front: str
    #: At the end, but only after a comma or where nothing is being named.
    end_apart: Optional[str] = None
    #: Whether ``front`` may also sit behind the play verb («spiel bitte X»).
    #: Not in English, where "play Please Mr Postman" is a title.
    after_verb: bool = True


def c(pattern: str):
    """Compiled, case-insensitive — every pack builds its patterns with this."""
    return re.compile(pattern, re.I)
