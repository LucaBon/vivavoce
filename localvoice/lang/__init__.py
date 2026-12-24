"""Language registry: one module per spoken language, discovered by itself.

The router asks this package which languages exist; each language is a *pack*
(a data-only module, contract in ``base.py``). Adding a language is dropping an
``xx.py`` in here, with its word lists beside it in ``moods_xx.py``,
``numbers_xx.py`` and ``words_xx.py`` —
plus its message catalog in ``engine/catalogs/`` and a test suite modeled on
``tests/test_english.py``. Nothing else changes; German (2026-08-28) is the
proof, and it needed no edit to the router at all.

Discovery is deliberate about failure: a pack missing part of the contract
breaks the import loudly at startup, not a routing step quietly at runtime.
"""

from __future__ import annotations

import importlib
import pkgutil

REQUIRED = ("CODE", "PATTERNS", "NUM_WORDS", "ORDINAL_WORDS",
            "MINUTE_WORDS", "DURATIONS", "DURATION_TAIL", "MOOD_WORDS",
            "PLAY_VERBS", "COURTESY")

#: ``{"it": <module lang.it>, "en": <module lang.en>, ...}``
PACKS = {}

for _info in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
    _mod = importlib.import_module(f"{__name__}.{_info.name}")
    if not hasattr(_mod, "CODE"):
        continue  # base.py and friends: helpers, not packs
    _missing = [attr for attr in REQUIRED if not hasattr(_mod, attr)]
    if _missing:
        raise ImportError(
            f"language pack {__name__}.{_info.name} is missing {_missing}")
    PACKS[_mod.CODE] = _mod

# Spoken media (``spoken_xx.py``) and the transport phrases that carry a play
# verb (``transport_xx.py``) and shuffle, repeat, mute and the like
# (``everyday_xx.py``): more patterns per language, kept in modules of
# their own — see ``spoken_it.py`` for why — and folded into the pack's table
# here, so the router reads one ``PATTERNS`` and the key-parity test holds
# them like the rest. Required, for the reason the contract is: a
# language that forgot them would answer «vai avanti di 30 secondi» by
# skipping the track, which is what the step exists to stop.
for _code, _mod in PACKS.items():
    for _part in ("spoken", "transport", "everyday"):
        try:
            _more = importlib.import_module(f"{__name__}.{_part}_{_code}")
        except ModuleNotFoundError as exc:
            raise ImportError(
                f"language pack {_mod.__name__} has no {_part}_{_code}.py") from exc
        _mod.PATTERNS.update(_more.PATTERNS)
