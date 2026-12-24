"""German connectors.

«von» does two jobs, and ``parse_song_query`` runs the album step first for
exactly that reason: «Time von dem Album Dark Side» is split on the album
phrase before the artist step ever sees the «von».

It is also a preposition before a pronoun, so «Ein Teil von mir» must not go
looking for a singer called "mir" — the German half of what
``NOT_AN_ARTIST`` does for «più» and for «me».
"""

from __future__ import annotations

CODE = "de"

LEAD_FILLER = (r"d(?:as|en)\s+lied|d(?:er|en)\s+song"
               r"|das\s+st(?:ü|ue)ck|den\s+titel")

# «Time aus dem Album Dark Side», «vom Album …».
ALBUM_SEP = r"(?:aus|auf)\s+dem\s+album|vom\s+album|von\s+dem\s+album"

# The article goes with the connector: «von den Beatles» is by "Beatles".
ARTIST_SEP = r"von\s+den\s+|von\s+der\s+|von\s+"

NOT_AN_ARTIST = {
    "mir", "dir", "uns", "euch", "ihm", "ihr", "ihnen", "mich", "dich",
    "sich", "hier", "dort", "jetzt", "allen", "alle", "einem", "einer",
    "keinem", "niemandem", "damals", "heute", "musik", "lieder",
}

# See connectors/it.py. Written folded as well as spelled, because
# ``_normalize`` folds the umlaut before the lookup sees it: «Stück» arrives
# as "stuck".
PICK_FILLER = {
    "der", "die", "das", "den", "dem", "des", "ein", "eine", "einen",
    "einem", "einer", "lied", "song", "stuck", "titel", "album", "platte",
    "playlist", "bitte", "danke", "mal", "mir",
}

# See connectors/it.py: «ein Lied von den Beatles» is some of an artist.
SOME_OF = (r"(?:ein\s+bisschen\s+|ein\s+wenig\s+)?(?:etwas|was)|irgend(?:et)?was"
           r"|ein\s+bisschen|ein\s+wenig"
           r"|(?:irgend)?(?:ein(?:en|e)?|'?ne?n?)\s+(?:lied|song|st(?:ü|ue)ck|titel"
           r"|album|platte|cd|schallplatte)")

OF = r"von\s+den\s+|von\s+der\s+|von\s+"

# «ein bisschen Pink Floyd», «etwas Queen». No bare «was»: «Was ist das».
SOME = r"ein\s+bisschen|ein\s+wenig|etwas"

# The dative plural: «von den Ärzten» are Die Ärzte.
CASE_ENDING = r"n"

# The article put before a band that has none: «die Queen». The plural only: a
# singular one opens too many titles.
BAND_ARTICLE = r"die"
