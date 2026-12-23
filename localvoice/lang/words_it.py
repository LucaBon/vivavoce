"""Italian word lists the patterns are built from. See ``words_de.py`` — the
pack holds the grammar, its word lists live beside it.
"""

from __future__ import annotations

_LOCAL = r"(?:dalla mia musica|dal disco|in locale|dalla libreria)"

# The play verbs. ONE list, read by every pattern that needs one, as in
# ``words_fr.py`` and ``words_es.py``: written out ten times, «mettimi» was in
# the mood step alone, so «mettimi Time» was not understood and «mettimi Don't
# Stop Me Now» — no play verb, a stop word — paused the music.
#
# No braces in here: ``service_suffix`` is expanded with ``str.format``.
_PLAY = (r"(?:(?:ri)?metti(?:mi|ci)?|riproduci(?:mi)?|suona(?:mi|ci)?"
         r"|fai\s+partire|fa(?:mmi|cci)\s+(?:sentire|ascoltare)"
         r"|(?:voglio|vorrei)\s+(?:sentire|ascoltare))")

# "of", the way Italian introduces an artist: «di Vasco», «dei Pink Floyd»,
# «dell'Orchestra». The elided forms take no space after them.
_DI = r"(?:dell['’]\s*|(?:di|dei|degli|delle|dello|della|del)\s+)"

# Courtesy that ends a sentence and is part of nothing (see
# ``parsing.clean_command``): the first is taken off after anything, the
# second only after a comma or outside a request that names something.
# «Mille grazie» is a title; «metti Time grazie» is a person being polite.
COURTESY = (r"per\s+(?:favore|piacere|cortesia)"
            r"|(?<!mille\s)(?<!tante\s)(?<!molte\s)grazie", None)

# What may follow the name in «blocca X» and is not part of it.
_BLOCK_END = r"(?:,?\s+(?:per\s+(?:favore|piacere|cortesia)|grazie))*\s*$"
