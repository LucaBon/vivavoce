"""English word lists the patterns are built from. See ``words_de.py`` — the
pack holds the grammar, its word lists live beside it.
"""

from __future__ import annotations

_LOCAL = r"(?:from my (?:music|library)|from the library|locally)"

# Courtesy that ends a sentence — see words_it.py. Thanks count only after a
# comma, or where nothing is being named: "play I Thank You" is a record.
COURTESY = (r"(?<!pretty\s)(?<!yes\s)(?<!say\s)please",
            r"thanks|thank\s+you")

# What may follow the name in "block X" and is not part of it. The thanks only
# after a comma: "block Thank You" is a request about a song.
_BLOCK_END = r"(?:,?\s+please|,\s*thank(?:s|\s+you))*\s*$"
