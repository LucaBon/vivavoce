"""English connectors.

«by» is the whole of the artist side, and it is also an ordinary English word:
«Stand By Me» is a title and not a request for a singer called «Me». That is
what ``NOT_AN_ARTIST`` is for here — the English half of what «più» is to
Italian and «mir» to German.
"""

from __future__ import annotations

CODE = "en"

LEAD_FILLER = r"the\s+song"

ALBUM_SEP = r"from\s+(?:the\s+)?album"

ARTIST_SEP = r"by\s+"

NOT_AN_ARTIST = {
    "me", "you", "us", "it", "her", "him", "them", "myself", "yourself",
    "now", "here", "there", "one", "two", "all", "more", "less", "everyone",
    "music", "songs", "tunes",
}

# See connectors/it.py: what may be left over once a candidate's title is
# taken out of a request and the pick still stands.
PICK_FILLER = {
    "the", "a", "an", "song", "track", "tune", "album", "record", "disc",
    "playlist", "please", "thanks", "now",
}

# See connectors/it.py: "a song by the Beatles" is some of an artist.
SOME_OF = (r"something|anything|(?:an?|any|one)\s+(?:song|track|tune|album|record|cd)"
           r"|some\s+stuff")

OF = r"by\s+(?:the\s+)?"

# "some Pink Floyd": no connector, so "Some Might Say" is only told apart by
# there being a record of that name. No bare "a little": "A Little Respect".
SOME = r"some|a\s+(?:little\s+)?bit\s+of"

# No ending a sentence adds to a name: that is German's dative.
CASE_ENDING = None

# None is put before a band that has none: "The" is part of the name.
BAND_ARTICLE = None
