"""Italian word lists the patterns are built from. See ``words_de.py`` — the
pack holds the grammar, its word lists live beside it.
"""

from __future__ import annotations

from .base import Courtesy

_LOCAL = r"(?:dalla mia musica|dal disco|in locale|dalla libreria)"

# The play verbs. ONE list, read by every pattern that needs one, as in
# ``words_fr.py`` and ``words_es.py``: written out ten times, «mettimi» was in
# the mood step alone, so «mettimi Time» was not understood and «mettimi Don't
# Stop Me Now» — no play verb, a stop word — paused the music.
#
# No braces in here: ``service_suffix`` is expanded with ``str.format``.
_PLAY = (r"(?:(?:ri)?metti(?:mi|ci)?|riproduci(?:mi)?|suona(?:mi|ci)?"
         r"|fai\s+partire|fa(?:mmi|cci)\s+(?:sentire|ascoltare)"
         r"|mi\s+fai\s+(?:sentire|ascoltare)"
         r"|(?:voglio|vorrei|mi\s+piacerebbe)\s+(?:sentire|ascoltare)"
         r"|(?:mi\s+)?(?:puoi|potresti)\s+(?:metter(?:e|mi|ci)|suonare|riprodurre"
         r"|far(?:mi|ci)?\s+(?:sentire|ascoltare|partire)))")

# What may stand in front of a transport command: a closed list, because the
# words it must never admit are the ones a title starts with.
_LEAD = r"(?:(?:ok|e|ora|adesso|dai|allora|no|per\s+favore|scusa)[,\s]+)*"

# «Abbassa un po'», «è troppo forte»: the volume with nobody naming it. Each is
# the WHOLE sentence — «Troppo forte per me» is a title.
_BIT = (r"(?:\s+(?:(?:di\s+)?un\s+(?:p[oò]['’]?|pochino|pelo|filo|tantino)"
        r"|ancora|leggermente|appena|(?:di\s+)?pi[uù]|adesso|ora|subito))*")
_IT_IS = (rf"^{_LEAD}(?:(?:la\s+musica|il\s+volume|questa(?:\s+canzone)?)\s+)?"
          r"(?:(?:è|e['’]?|sta)\s+)?(?:un\s+p[oò]['’]?\s+|davvero\s+)?")
_THE_SOUND = r"(?:\s+(?:la\s+musica|il\s+volume|qui))?\s*$"
_LOUDER = (rf"^{_LEAD}(?:alza|aumenta)(?:l[oa])?{_BIT}\s*$"
           rf"|{_IT_IS}troppo\s+(?:piano|bass[oa]){_THE_SOUND}"
           rf"|^{_LEAD}non\s+si\s+sente(?:\s+(?:niente|nulla|bene))?\s*$")
_SOFTER = (rf"^{_LEAD}(?:abbassa|diminuisci)(?:l[oa])?{_BIT}\s*$"
           rf"|{_IT_IS}troppo\s+(?:forte|alt[oa]){_THE_SOUND}")

# "of", the way Italian introduces an artist: «di Vasco», «dei Pink Floyd»,
# «dell'Orchestra». The elided forms take no space after them.
_DI = r"(?:dell['’]\s*|(?:di|dei|degli|delle|dello|della|del)\s+)"

# Courtesy that ends a sentence and is part of nothing (see
# ``parsing.clean_command``). «Mille grazie» is a title; «metti Time grazie»
# is a person being polite.
_PLEASE = r"per\s+(?:favore|piacere|cortesia)"
COURTESY = Courtesy(
    end=_PLEASE + r"|(?<!mille\s)(?<!tante\s)(?<!molte\s)grazie",
    front=_PLEASE)
