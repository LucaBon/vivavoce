"""English word lists the patterns are built from. See ``words_de.py`` — the
pack holds the grammar, its word lists live beside it.
"""

from __future__ import annotations

from .base import Courtesy

_LOCAL = r"(?:from my (?:music|library)|from the library|locally)"

# Courtesy that ends a sentence — see words_it.py. Thanks count only after a
# comma, or where nothing is being named: "play I Thank You" is a record.
COURTESY = Courtesy(
    end=r"(?<!pretty\s)(?<!yes\s)(?<!say\s)please",
    front="please", end_apart=r"thanks|thank\s+you", after_verb=False)
