"""How far a spoken jump goes: «1 minuto e 30 secondi», "a quarter of an hour".

Out of ``intents_spoken.py`` because none of it routes: words in, seconds out,
no state. Read in all five languages at once, like the number tables it is
built on (``parsing.py``) and for their reason.
"""

from __future__ import annotations

import re
import unicodedata

from parsing import _minutes_of

#: «mezzo minuto», "half a minute", «eine halbe Minute», «une demi-minute»,
#: «medio minuto»: thirty seconds. Half a *second* is not a jump anybody
#: means, and is asked again rather than read as thirty.
_HALF = ("mezzo", "mezza", "mezz", "half", "halb", "halbe", "halben", "demi",
         "demie", "medio", "media")
#: A quarter, and the plural that takes a count in front («tre quarti»).
_QUARTER = ("quarto", "quarti", "quarter", "quarters", "viertel", "quart",
            "quarts", "cuarto", "cuartos")
#: German says "one and a half" as a number of its own.
_AND_A_HALF = {"anderthalb": 1, "eineinhalb": 1, "zweieinhalb": 2,
               "dreieinhalb": 3}
#: «un paio di», "a couple of", «un par de», «ein paar»: two.
_PAIR = ("paio", "couple", "par", "paar")
#: The words that join the parts of a spoken number — «treinta y cinco»,
#: «vingt et un», "a couple of" — and add nothing to it. Dropped anywhere.
_CONJUNCTIONS = ("e", "y", "und", "et", "and", "of", "di", "de", "d")
#: Articles, which are ALSO the word for one: «un minuto» is a minute, but in
#: «vingt et une» the «une» is the one of twenty-one. So they are dropped only
#: in front of an amount — never after a conjunction, where they count.
_ARTICLES = ("a", "an", "un", "uno", "una", "une", "ein", "eine", "einen",
             "einer")

#: Every unit of time the packs' ``_UNIT`` lookaheads let through -> seconds.
_UNITS = dict.fromkeys(
    ("secondo", "secondi", "second", "seconds", "sec", "secs", "sekunde",
     "sekunden", "seconde", "secondes", "segundo", "segundos"), 1)
_UNITS.update(dict.fromkeys(
    ("minuto", "minuti", "minute", "minutes", "min", "mins", "minuten",
     "minutos"), 60))
_UNITS.update(dict.fromkeys(
    ("ora", "ore", "hour", "hours", "stunde", "stunden", "heure", "heures",
     "hora", "horas"), 3600))
#: Units written into the word in front of them, split before reading.
_WELDED = re.compile(r"\b(mezz|viertel|dreiviertel)(ora|stunden?)\b")


def _number(words):
    """Words -> int by the merged number tables, or None.

    The longest run of words that the tables know as one entry is read
    first, because French multiplies where the others add: «quatre-vingt-dix»
    is ninety, and summed a part at a time it was thirty-four. What is left
    after the longest entries is added up — «forty five», «quarante-cinq»,
    «treinta y un» — which is how all five languages say the rest.
    """
    total, i = 0, 0
    while i < len(words):
        for j in range(len(words), i, -1):
            span = words[i:j]
            value = next((v for v in (_minutes_of(" ".join(span)),
                                      _minutes_of("-".join(span)))
                          if v is not None), None)
            if value is not None:
                total += value
                i = j
                break
        else:
            if words[i] in _CONJUNCTIONS and 0 < i < len(words) - 1:
                i += 1  # «vingt ET une»: joins, adds nothing
                continue
            return None
    return total


#: Levels that are not numbers, folded, in all five languages.
_LEVELS = dict.fromkeys(
    ("meta", "mezzo", "half", "halfway", "halb", "halbe", "halben", "halber",
     "halfte", "haelfte", "moitie", "mi", "mitad", "medio", "media", "medias"), 50)
_LEVELS.update(dict.fromkeys(
    ("massimo", "tutto", "palla", "manetta", "full", "max", "maximum", "top",
     "all way up", "voll", "volle", "voller", "maximal", "maximale",
     "maximaler", "anschlag", "fond", "plein", "maximo", "tope", "todo"), 100))
_LEVELS.update(dict.fromkeys(
    ("minimo", "minimum", "min", "minimal", "minimale", "minimaler",
     "all way down"), 0))
#: What may stand in front of one and says nothing.
_LEVEL_FILLER = ("a", "al", "au", "the", "la", "il", "le", "el", "die", "das",
                 "to", "its")


def spoken_level(text):
    """A volume said on its own («trenta», "forty-five", 30, «la metà», "full")
    -> int or None."""
    words = [w for w in re.split(r"[\s-]+", (text or "").strip().lower()) if w]
    number = _number(words) if words else None
    if number is not None:
        return number
    folded = "".join(ch for ch in unicodedata.normalize("NFKD", " ".join(words))
                     if not unicodedata.combining(ch))
    return _LEVELS.get(" ".join(
        w for w in folded.split() if w not in _LEVEL_FILLER))


def _count(words):
    """A spoken amount of one or more words -> int, or None when any word of
    it is not part of a number."""
    if any(w in _PAIR for w in words):
        rest = [w for w in words if w not in _PAIR]
        ok = all(w in _CONJUNCTIONS or w in _ARTICLES for w in rest)
        return 2 if ok else None
    return _number(words) if words else None


def _fraction(words, size):
    """«un quarto d'», "three quarters of an" of a unit ``size`` seconds long
    -> seconds, or None when ``words`` name no quarter."""
    at = next((i for i, w in enumerate(words) if w in _QUARTER), None)
    if at is None or size == 1 or any(
            w not in _CONJUNCTIONS + _ARTICLES for w in words[at + 1:]):
        return None
    ahead = words[:at]
    n = 1 if all(w in _ARTICLES for w in ahead) else _number(ahead)
    return n * size // 4 if n in (1, 3) else None


def seek_seconds(amount: str, unit: str, plus: str = ""):
    """``(amount, unit)`` as said -> seconds, or ``None`` when the amount is
    not a number anybody could have meant. ``plus`` is the «e mezzo» / "and
    a half" that may follow the unit: half of one more of it.

    A half inside the amount is the same thing said before the unit — "one
    and a half minutes" — and a half on its own («mezzo minuto», "half a
    minute") is thirty seconds. Half of a second is not a jump anybody means,
    and is asked again.
    """
    words = [w for w in re.split(r"[\s-]+", (amount or "").strip().lower()) if w]
    size = _UNITS.get((unit or "").lower(), 1)
    if size > 1 and len(words) == 1 and words[0] in _AND_A_HALF and not plus:
        return _AND_A_HALF[words[0]] * size + size // 2
    quarter = _fraction(words, size)
    if quarter:
        return quarter if not plus else None
    half = next((i for i, w in enumerate(words) if w in _HALF), None)
    if half is not None:
        if size == 1 or plus or any(w not in _ARTICLES for w in words[half + 1:]):
            return None
        whole = words[:half]
        while whole and whole[-1] in _CONJUNCTIONS + _ARTICLES:
            whole = whole[:-1]  # "one AND A half"
        if not whole or all(w in _ARTICLES for w in whole):
            return size // 2
        n = _count(whole)
        return n * size + size // 2 if n else None
    n = _count(words)
    if not n:
        return None
    if plus:
        return n * size + size // 2 if size > 1 else None
    return n * size


def _tail(words, size):
    """What follows the last unit: «e mezza», "and a quarter", «e 30» — half,
    a quarter, or that many of the next unit down. None when it is none."""
    if size == 1 or not words:
        return None
    if words[0] in _CONJUNCTIONS:
        words = words[1:]
    core = [w for w in words if w not in _ARTICLES]
    if len(core) == 1 and core[0] in _HALF:
        return size // 2
    quarter = _fraction(words, size)
    if quarter:
        return quarter
    n = _count(words)
    return n * size // 60 if n and n < 60 else None


def span_seconds(text: str):
    """A whole spoken span -> seconds, or ``None`` when any word of it is not
    part of one.

    Every part is read and none is skipped: «1 minuto e 30 secondi» stopped
    matching at the first unit, fell through to «avanti», and skipped the
    track — on an audiobook in one file, the whole book.
    """
    t = re.sub(r"['’]", " ", (text or "").lower())
    t = _WELDED.sub(r"\1 \2", re.sub(r"(\d)([^\W\d_])", r"\1 \2", t))
    total, amount, last = 0, [], None
    for word in re.split(r"[\s,-]+", t.replace("dreiviertel", "drei viertel")):
        size = _UNITS.get(word)
        if size is None:
            amount += [word] if word else []
            continue
        if last is not None:
            if size >= last:
                return None  # «due minuti un'ora»: not a span anyone says
            if amount and amount[0] in _CONJUNCTIONS:
                amount = amount[1:]
        seconds = seek_seconds(" ".join(amount), word)
        if seconds is None:
            return None
        total, amount, last = total + seconds, [], size
    if last is None:
        return None
    if amount:
        rest = _tail(amount, last)
        if rest is None:
            return None
        total += rest
    return total
