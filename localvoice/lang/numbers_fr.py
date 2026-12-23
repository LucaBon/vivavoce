"""French spoken numbers and durations — the tables ``fr.py`` exposes. See
``numbers_it.py`` for why they live beside the patterns rather than in them,
and ``numbers_de.py`` for why an accented word is written twice: ``_as_number``
lowercases its token but does not fold it, so "deuxième" and "deuxieme" are two
different keys, and only one of them is what the recogniser wrote.
"""

from __future__ import annotations

from .base import c

# One to ten carry no accent — the one gift French gives this file.
NUM_WORDS = {
    "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5,
    "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
}

# Both spellings on every accented entry, plus the digit-and-suffix forms a
# recogniser writes when it decides the word was a number after all.
ORDINAL_WORDS = {
    "premier": 1, "première": 1, "premiere": 1, "1er": 1, "1ere": 1,
    # «seconde» is also a unit of time and «second» an ordinary adjective.
    # Both stay: the pick step is gated on an open list, so an ordinal can
    # only be read as one while there is something to pick from.
    "deuxième": 2, "deuxieme": 2, "second": 2, "seconde": 2, "2eme": 2,
    "troisième": 3, "troisieme": 3, "3eme": 3,
    "quatrième": 4, "quatrieme": 4,
    "cinquième": 5, "cinquieme": 5,
    "sixième": 6, "sixieme": 6,
    "septième": 7, "septieme": 7,
    "huitième": 8, "huitieme": 8,
    "neuvième": 9, "neuvieme": 9,
    "dixième": 10, "dixieme": 10,
}

MINUTE_WORDS = dict(NUM_WORDS)
MINUTE_WORDS.update({
    "quinze": 15, "vingt": 20, "trente": 30, "quarante": 40,
    "cinquante": 50, "soixante": 60,
    # Seventy, eighty and ninety twice each, because the lookup is a raw
    # ``.lower()`` on whatever the recogniser wrote and French counts these in
    # scores: they are hyphenated on paper and spaced by half the engines.
    # They reach the table intact only because the minute pattern below admits
    # both — the Italian, English and German ones all stop at the hyphen, and
    # ``_parse_minutes`` tries every pack in turn.
    "soixante-dix": 70, "soixante dix": 70,
    "quatre-vingts": 80, "quatre-vingt": 80, "quatre vingts": 80,
    "quatre vingt": 80,
    "quatre-vingt-dix": 90, "quatre vingt dix": 90,
    "zéro": 0, "zero": 0, "onze": 11, "douze": 12, "treize": 13,
    "quatorze": 14, "seize": 16, "cent": 100,
})
_TEENS = dict(NUM_WORDS, **{"onze": 11, "douze": 12, "treize": 13,
                            "quatorze": 14, "quinze": 15, "seize": 16,
                            "dix-sept": 17, "dix-huit": 18, "dix-neuf": 19})
# The compounds, by the rule French counts with: units after the plain tens,
# teens after sixty and eighty — and «et» only before a one or an eleven.
for _ten, _n, _table in (("dix", 10, ("sept", "huit", "neuf")),
                         ("vingt", 20, NUM_WORDS), ("trente", 30, NUM_WORDS),
                         ("quarante", 40, NUM_WORDS),
                         ("cinquante", 50, NUM_WORDS),
                         ("soixante", 60, _TEENS),
                         ("quatre-vingt", 80, _TEENS)):
    for _unit in _table:
        _i = _TEENS[_unit]
        if _i == 10 and _n in (20, 30, 40, 50):
            continue
        for _word in (f"{_ten}-{_unit}", f"{_ten}-et-{_unit}"):
            MINUTE_WORDS[_word] = MINUTE_WORDS[_word.replace("-", " ")] = _n + _i

# A spoken number as one token: hyphens and inner spaces both, because
# «quatre-vingt-dix» is one number written three ways. Lazy, so the literal
# that follows it in each pattern is what bounds it rather than the class.
_NUMTOK = r"[a-zà-öø-ÿœæ]+(?:[\s\-][a-zà-öø-ÿœæ]+)*?"

# The tail of a sleep command («arrête dans <tail>»), most specific first —
# see numbers_it.py for why the order carries the half-hour forms.
DURATIONS = (
    (c(r"^une\s+(?:petite\s+)?demi[\s\-]?heure\b"), 30),
    (c(r"^(?:un\s+)?quart\s+d\W?\s*heure\b"), 15),
    (c(r"^trois\s+quarts\s+d\W?\s*heure\b"), 45),
    (c(r"^(?:une|un|1)\s*heures?\s+et\s+demie?\b"), 90),
    (c(rf"^(\d+|{_NUMTOK})\s*heures?\s+et\s+demie?\b"), "hours_half"),
    (c(rf"^(\d+|{_NUMTOK})\s*heures?\s+et\s+(\d+|{_NUMTOK})"
       rf"\s*(?:minut\w*|min\b)"), "hours_minutes"),
    (c(r"^(?:une|un|1)\W?\s*heure\b"), 60),
    (c(rf"^(\d+|{_NUMTOK})\s*heures\b"), "hours"),
    (c(rf"^(\d+|{_NUMTOK})\s*(?:minut\w*|min\b)"), "minutes"),
    (c(rf"^(\d+|{_NUMTOK})\s*(?:secondes|sec\b)"), "seconds"),
)

# See DURATION_TAIL in numbers_it.py.
DURATION_TAIL = (r"s['\u2019]?il\s+te\s+pla[iî]t",
                 r"s['\u2019]?il\s+vous\s+pla[iî]t",
                 r"stp", r"merci", r"exactement", r"environ")
