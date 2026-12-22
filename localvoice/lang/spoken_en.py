"""English phrases for spoken media. See ``spoken_it.py`` for why these live
beside the pack, and why the direction is a lookahead."""

from __future__ import annotations

from .base import c

# Not a bare "second": "go back to the second song" is no jump.
_UNIT = (r"(?:seconds|secs?|(?:a|one|1|half\s+a)\s+second|minutes?|mins?"
         r"|hours?)")
_VERB = r"(?:skip|go|jump|move|fast[\s-]?forward|rewind|wind)"
_DIR = r"(?:back(?:wards?)?|forward|ahead)"
# Where a jump may start or end, and the unit it must name. What sits between
# is captured whole and read by ``spans.span_seconds``; when that cannot read
# it the router asks. It must never fall through: the next step to look at
# the sentence skips the track. See ``spoken_it.py``.
_BODY = (rf"(?=(?:{_VERB}|{_DIR})\b|.*\b{_DIR}\s*$)(?=.*\b{_UNIT}\b)"
         rf"(?:{_VERB}\s+)?(?:{_DIR}\s+)?(?:by\s+|for\s+|the\s+next\s+)?"
         rf"(?P<span>.+?)(?:\s+{_DIR})?\s*$")
_BACK = r"(?=.*\b(?:back(?:wards?)?|rewind)\b)"

#: "speed 1.5", "play faster/slower", "read faster". Not gated on is_play —
#: see intents_spoken._route_spoken.
_NUM = r"\d+(?:[.,]\d+)?"
_SPEED_VALUE = rf"speed\s+{_NUM}"
_SPEED_WORD = r"(?:play|read)\s+(?:faster|slower)"

PATTERNS = {
    "speed": c(rf"^(?:{_SPEED_VALUE}|{_SPEED_WORD})\s*$"),
    "seek_back": c(rf"^{_BACK}{_BODY}"),
    "seek_fwd": c(rf"^(?!.*\b(?:back(?:wards?)?|rewind)\b)"
                  rf"(?=.*\b(?:forward|ahead|skip)\b){_BODY}"),
    # "audiobook" is the marker; "read me the book X" the other way to ask.
    # Never "play the book X": that is a title as often as a request.
    "audiobook": c(r"^(?:(?:(?:play|put\s+on|start|listen\s+to|read)\s+)?"
                   r"(?:the\s+|an\s+|my\s+)?audio\s*book"
                   r"|read\s+(?:me\s+)?(?:the|a)\s+book)\s+(.+)$"),
    # "resume the book X", "continue the audiobook X": the same lookup as
    # "audiobook", worded as a return rather than a start (T5.6). The noun is
    # required so a bare "resume"/"continue" keeps meaning the transport's
    # own play/unpause.
    "resume_book": c(r"^(?:resume|continue)\s+"
                     r"(?:the\s+|an?\s+|my\s+)?(?:audio\s*book|book)\s+(.+)$"),
    # Chapters (T5.6): "chapter" is in every one, so a bare "next"/"back"
    # keeps skipping the track. A near miss is worse than "not understood": it
    # falls through to next/previous track, which on a one-file .m4b skips the
    # book — hence the comma Whisper puts before "please".
    "chapter_next": c(r"^(?:(?:(?:go|skip|jump|move)\s+(?:on\s+)?(?:to\s+)?|play\s+)?"
                      r"(?:the\s+)?next\s+chapter"
                      r"|skip\s+(?:this\s+|the\s+)?chapter"
                      r"|(?:go\s+|skip\s+)?(?:forward|ahead)\s+(?:a|one)\s+chapter"
                      r"|chapter\s+(?:forward|ahead))"
                      r"(?:,?\s+please)?\s*$"),
    "chapter_prev": c(r"^(?:(?:(?:go|skip|jump|move)\s+(?:back\s+)?(?:to\s+)?"
                      r"|play\s+|back\s+to\s+)?"
                      r"(?:the\s+)?previous\s+chapter"
                      r"|(?:go\s+|skip\s+)?back\s+(?:a|one)\s+chapter"
                      r"|chapter\s+back)"
                      r"(?:,?\s+please)?\s*$"),
    "chapter_which": c(r"^(?:what|which)\s+chapter"
                       r"(?:\s+(?:am\s+i\s+(?:on|in|at)|are\s+we\s+(?:on|in|at)|is\s+(?:this|it)))?\s*$"),
}
