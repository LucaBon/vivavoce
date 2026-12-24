"""French connectors — the language this package exists for.

«de» is how French names an artist («Ne me quitte pas de Jacques Brel»), and
it is also two letters that begin a great many names. Shared with every other
language it broke Italian outright: ``parse_song_query`` takes the LAST
connector, so «la canzone di Marinella di De André» split at the «De» and went
looking for a singer called «André». That is what ended the one shared pile,
and every language has answered for its own words since.

``d['’]`` carries ``\\s*`` rather than ``\\s+`` because elision leaves no space
behind: «d'Édith Piaf» is one word to a keyboard and two to a reader.
"""

from __future__ import annotations

CODE = "fr"

LEAD_FILLER = r"la\s+chanson|le\s+morceau|le\s+titre|la\s+piste"

ALBUM_SEP = (r"de\s+l['’]?\s*album|dans\s+l['’]?\s*album|sur\s+l['’]?\s*album"
             r"|du\s+disque|de\s+l['’]?\s*opus")

# Longest first: `de\s+` would otherwise eat the head of «de la» and hand the
# artist step "la Callas" as a title.
ARTIST_SEP = r"par\s+|d['’]\s*|des\s+|du\s+|de\s+"

# «Le Temps de Vivre» must not go looking for a singer called «vivre» — the
# French half of what ``NOT_AN_ARTIST`` does for «più» in it.py and «mir» in
# de.py. Written normalized (no accents, no apostrophes), because that is the
# form ``_normalize`` hands the lookup.
NOT_AN_ARTIST = {
    "moi", "toi", "lui", "elle", "nous", "vous", "eux", "elles", "soi",
    "ici", "la", "ca", "cela", "celui", "celle", "ceux", "rien", "tout",
    "tous", "personne", "quelquun", "toujours", "jamais", "maintenant",
    "demain", "hier", "plus", "moins", "vivre", "aimer", "rever", "partir",
    "toi meme", "nouveau", "trop", "peu", "loin", "pres",
    "noel", "musique", "chansons", "son",
}

# See connectors/it.py. Elision is split into its own token by ``_normalize``,
# so «l'album» arrives as "l album" and "l" has to be here on its own.
PICK_FILLER = {
    "le", "la", "les", "l", "un", "une", "chanson", "morceau", "titre",
    "piste", "album", "disque", "playlist", "moi", "stp", "merci",
    "s", "il", "te", "vous", "plait",
}

# See connectors/it.py: «une chanson des Beatles» is some of an artist, and
# «Quelque chose de Tennessee» is a record.
SOME_OF = (r"quelque\s+chose|un\s+peu|un\s+truc"
           r"|une\s+chanson|un\s+(?:morceau|titre|disque|album|cd|vinyle)")

OF = r"de\s+la\s+|de\s+l['’]\s*|d['’]\s*|des\s+|du\s+|de\s+"

# «mets du Pink Floyd».
SOME = r"du"

# No ending a sentence adds to a name: that is German's dative.
CASE_ENDING = None

# The article put before a band that has none: «les Queen». The plural only: a
# singular one opens too many titles.
BAND_ARTICLE = r"les"
