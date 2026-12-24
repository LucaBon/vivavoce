"""English word lists the patterns are built from. See ``words_de.py`` — the
pack holds the grammar, its word lists live beside it.
"""

from __future__ import annotations

from .base import Courtesy

_LOCAL = r"(?:from my (?:music|library)|from the library|locally)"

# The play verbs — one list, as in ``words_it.py``. ``put`` alone is not here:
# "put X on" is a shape of its own.
_PLAY = (r"(?:play|put\s+on|start|listen\s+to"
         r"|(?:i\s+want\s+to|i['’]?d\s+like\s+to|i\s+would\s+like\s+to)\s+hear"
         # "let's hear it for the boy", "let me hear you": nothing is named
         r"|(?:let['’]?s|let\s+me)\s+hear(?!\s+(?:you|it)\b(?!['’])))")

# "play ME some Oasis". Only in front of a determiner: "Me and Bobby McGee",
# "Me Against the Music" and «Me Porto Bonito» are titles.
_ME = r"(?:(?:me|us)\s+(?=(?:an?|the|some|something|anything|my|any)\b))?"

# What may stand in front of a transport command — see words_it.py.
_LEAD = r"(?:(?:ok(?:ay)?|now|and|no|hey|please)[,\s]+)*"

# The volume with nobody naming it, whole sentence — see words_it.py.
_BIT = (r"(?:\s+(?:(?:just\s+)?a\s+(?:little\s+)?(?:bit|little|touch|notch)(?:\s+more)?"
        r"|slightly|some\s+more|more|now))*")
_IT_IS = (rf"^{_LEAD}(?:(?:it|this|that|the\s+(?:music|volume|sound))"
          r"(?:['’]?s|\s+is)\s+)?(?:(?:a\s+(?:little\s+)?bit|way|much|far)\s+)?too\s+")
_LOUDER = (rf"^{_LEAD}(?:turn\s+(?:that\s+|this\s+)?up|raise\s+it){_BIT}\s*$"
           rf"|{_IT_IS}(?:quiet|soft|low)\s*$"
           rf"|^{_LEAD}i\s+can(?:['’]?t|not)\s+hear\s+(?:it|anything|the\s+music)\s*$")
_SOFTER = (rf"^{_LEAD}(?:turn\s+(?:that\s+|this\s+)?down|lower\s+it){_BIT}\s*$"
           rf"|{_IT_IS}(?:loud|noisy|high)\s*$|^{_LEAD}not\s+so\s+loud\s*$")

# Courtesy that ends a sentence — see words_it.py. Thanks count only after a
# comma, or where nothing is being named: "play I Thank You" is a record.
COURTESY = Courtesy(
    end=r"(?<!pretty\s)(?<!yes\s)(?<!say\s)please",
    front="please", end_apart=r"thanks|thank\s+you", after_verb=False)
