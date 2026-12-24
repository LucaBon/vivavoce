"""«Per favore», «grazie» and the like, taken off a sentence.

The words are each pack's (``COURTESY``, contract in ``lang/base.py``); the
rules are here, once, for every language. No pattern has to step over a
courtesy that opens or closes a sentence: ``parsing.clean_command`` has taken
it off before any of them looks. What the packs still carry is the courtesy
with a filler word on its far side («s'il te plaît maintenant», «ok, per
favore, spegni»), which is not at either end.
"""

from __future__ import annotations

import re


def _names_nothing_yet(head, P):
    """Whether ``head`` stops right where a name is due: «metti», "play the
    album", "block". What follows is then the name, courteous or not."""
    return any(m and m[m.lastindex].strip() == "x" for m in (
        P[key].search(f"{head} x") for key in (
            "generic_play", "album", "playlist", "artist", "radio",
            "block_add", "block_remove")))


def _names_something(head, P):
    """A request with a name in it — and not a pick, which has none."""
    if P["choose_article"].match(head) or P["choose_number"].match(head):
        return False
    return bool(P["is_play"].search(head) or P["block_add"].match(head)
                or P["block_remove"].match(head))


def _off_the_end(t, pack):
    """``t`` without the courtesy it ends with.

    It broke every pattern that ends at «$»: «la seconda grazie» was no pick,
    «sì, grazie» no answer, «vai avanti di 30 secondi, grazie» a skipped
    track, and «metti Time in cucina per favore» no room.

    Titles end in these words too, so the word stays when it is the name
    itself ("play Thank You", «blocca Grazie»), when it only repeats what
    comes before it ("Please Please Please"), and — for the words a pack
    lists apart — when a request names something and no comma sets it off
    ("play I Thank You"). What that costs is a title that ends in "please"
    after another word, bar the ones the pack exempts.
    """
    P, words = pack.PATTERNS, pack.COURTESY
    while True:
        for alts, needs_comma in ((words.end, False), (words.end_apart, True)):
            m = alts and re.search(rf"(?:\s*(,)\s*|\s+)((?:{alts}))$", t, re.I)
            if not m:
                continue
            head, said = t[:m.start()].rstrip(" ,"), m.group(2).lower()
            if not head or head.lower().endswith(said):
                continue
            if not m.group(1) and (_names_nothing_yet(head, P) or (
                    needs_comma and _names_something(head, P))):
                continue
            t = head
            break
        else:
            return t


def _off_the_front(t, pack):
    """``t`` without the "please" it opens with, or that follows its verb.

    «Per favore vai avanti di 30 secondi» skipped the track and «bitte die 2»
    was no pick: the patterns for both are anchored at the start.

    Only the asking words: nobody opens with a thank-you unless it is a title
    («Gracias a la vida»). A title can open with "please" too, but only a bare
    one gets here — said to pick a row, and the rest of it still names the
    row. "Please Please Me" is left alone: the word repeats, so it is a name.
    """
    words = pack.COURTESY
    m = re.match(rf"({words.front})(?:\s*,\s*|\s+)(.+)$", t, re.I)
    if m and not m.group(2).lower().startswith(m.group(1).lower()):
        return m.group(2)
    if words.after_verb:
        verb = pack.PATTERNS["is_play"].match(t)
        m = verb and re.match(rf"\s*,?\s+({words.front})(?:\s*,\s*|\s+)(.+)$",
                              t[verb.end():], re.I)
        if m and not m.group(2).lower().startswith(m.group(1).lower()):
            return f"{verb.group(0).rstrip()} {m.group(2)}"
    return t


def without_courtesy(t, pack):
    """``t``, a sentence in ``pack``'s language, without the courtesy around
    the request in it."""
    return _off_the_front(_off_the_end(t, pack), pack)
