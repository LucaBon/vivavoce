"""Italian word lists the patterns are built from. See ``words_de.py`` — the
pack holds the grammar, its word lists live beside it.
"""

from __future__ import annotations

_LOCAL = r"(?:dalla mia musica|dal disco|in locale|dalla libreria)"

# What may follow the name in «blocca X» and is not part of it.
_BLOCK_END = r"(?:,?\s+(?:per\s+(?:favore|piacere|cortesia)|grazie))*\s*$"
