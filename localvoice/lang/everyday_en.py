"""English phrases for how the music plays — see ``everyday_it.py`` for why
each is the whole sentence, and why "play Shuffle" is still a song."""

from __future__ import annotations

from .base import c
from .words_en import _LEAD as _FILLER

_LEAD = rf"{_FILLER}(?:(?:can|could|would)\s+you\s+(?:please\s+)?)?"

_SONG = r"(?:song|track|tune|one)"
_THIS = rf"(?:(?:this|that)(?:\s+{_SONG})?|the\s+(?:song|track|tune)|it)"
#: "play the song Again" insists on a title, so after "play" it is THIS song.
_THIS_ONE = rf"(?:(?:this|that)(?:\s+{_SONG})?|it)"
_LOTS = (r"(?:everything|(?:all\s+)?(?:(?:the|my|these)\s+)?(?:songs|tracks|tunes)"
         r"|(?:the\s+|my\s+)?(?:music|queue|playlist)|(?:the|this)\s+(?:album|record))")
_SWITCH = r"(?:turn|switch)"
_STOP = r"(?:stop|disable|cancel|end|no)"
_SOUND = r"(?:the\s+)?(?:sound|audio)"
_START = r"from\s+the\s+(?:very\s+)?(?:beginning|start|top)"
_FAVS = r"(?:to|in|into|as|among)\s+(?:my\s+|the\s+|a\s+)?favou?rites?"
_PUT = r"(?:play|put|keep|start)"

PATTERNS = {
    "shuffle_off": c(rf"^{_LEAD}(?:{_SWITCH}\s+(?:off\s+(?:the\s+)?shuffle"
                     rf"|(?:the\s+)?shuffle\s+off)"
                     rf"|shuffle(?:\s+mode)?\s+off|unshuffle|{_STOP}\s+(?:the\s+)?shuffle(?:\s+mode)?"
                     rf"|(?:stop\s+shuffling|(?:don['’]?t|do\s+not)\s+shuffle)(?:\s+(?:{_LOTS}|it))?"
                     rf"|{_PUT}\s+(?:{_LOTS}|it|them)\s+in\s+(?:the\s+(?:right\s+)?|normal\s+)?order)\s*$"),
    "shuffle_on": c(rf"^{_LEAD}(?:shuffle(?:\s+(?:{_LOTS}|it|this|them))?|shuffle(?:\s+mode)?\s+on"
                    rf"|{_SWITCH}\s+(?:on\s+(?:the\s+)?shuffle|(?:the\s+)?shuffle\s+on)(?:\s+mode)?"
                    rf"|(?:enable|start)\s+(?:the\s+)?shuffle\s+mode|enable\s+shuffle"
                    r"|(?:in\s+)?random\s+order|mix\s+(?:up\s+)?(?:the\s+)?songs(?:\s+up)?"
                    rf"|{_PUT}\s+(?:(?:{_LOTS}|it|this|them)\s+(?:on\s+(?:shuffle|random)"
                    r"|in\s+(?:a\s+)?(?:random|shuffled?)\s+(?:order|mode))|in\s+(?:a\s+)?random\s+order))\s*$"),
    "repeat_off": c(rf"^{_LEAD}(?:{_SWITCH}\s+(?:off\s+(?:the\s+)?(?:repeat|loop)"
                    rf"|(?:the\s+)?(?:repeat|loop)\s+off)"
                    rf"|(?:repeat|loop)(?:\s+mode)?\s+off|{_STOP}\s+(?:the\s+)?(?:repeat|loop)(?:\s+mode)?"
                    r"|(?:stop\s+(?:repeating|looping)|(?:don['’]?t|do\s+not)\s+(?:repeat|loop))"
                    rf"(?:\s+(?:{_LOTS}|{_THIS}))?)\s*$"),
    "repeat_all": c(rf"^{_LEAD}(?:(?:repeat|loop)\s+(?:all|{_LOTS})|(?:repeat"
                    rf"|loop)(?:\s+mode)?\s+on"
                    rf"|{_SWITCH}\s+(?:on\s+(?:the\s+)?(?:repeat|loop)|(?:the\s+)?(?:repeat|loop)\s+on)"
                    rf"|{_PUT}\s+{_LOTS}\s+on\s+(?:repeat|loop|a\s+loop))\s*$"),
    "repeat_one": c(rf"^{_LEAD}(?:(?:repeat|loop)(?:\s+{_THIS})?|repeat\s+one"
                    rf"|(?:put\s+{_THIS}|{_PUT}\s+{_THIS_ONE})\s+on\s+(?:repeat|loop|a\s+loop)"
                    rf"|play\s+{_THIS}\s+(?:over\s+and\s+over|again\s+and\s+again)(?:\s+again)?)\s*$"),
    "unmute": c(rf"^{_LEAD}(?:un-?\s?mute(?:\s+(?:it|{_SOUND}|the\s+(?:music|volume)))?"
                rf"|{_SWITCH}\s+(?:(?:back\s+)?on\s+{_SOUND}|{_SOUND}\s+(?:back\s+)?on)"
                rf"|put\s+{_SOUND}\s+back(?:\s+on)?|{_SOUND}\s+(?:back\s+)?on"
                rf"|{_SWITCH}\s+(?:off\s+(?:the\s+)?mute|(?:the\s+)?mute\s+off)|mute\s+off)\s*$"),
    "mute": c(rf"^{_LEAD}(?:mute(?:\s+(?:it|this|that|everything|{_SOUND}|the\s+(?:music|volume"
              rf"|radio)))?"
              rf"|(?:{_SWITCH}|cut|shut)\s+(?:off\s+(?:{_SOUND}|the\s+volume)|(?:{_SOUND}|the\s+volume)\s+off)"
              rf"|(?:cut|kill)\s+{_SOUND}|sound\s+off|mute\s+on|put\s+(?:it|the\s+(?:music|sound))\s+on\s+mute"
              r"|silence(?:\s+the\s+music)?)\s*$"),
    # "start again" alone is a resume (``resume_explicit``); with where from,
    # it is this.
    "restart": c(rf"^{_LEAD}(?:start\s+(?:over(?:\s+again)?|again)\s+{_START}"
                 rf"|start\s+over(?:\s+again)?"
                 rf"|start\s+{_THIS}\s+(?:over|again)(?:\s+again)?(?:\s+{_START})?"
                 rf"|re-?start(?:\s+{_THIS})?(?:\s+{_START})?"
                 rf"|(?:play|start)\s+(?:{_THIS}\s+)?(?:again\s+)?{_START}(?:\s+again)?"
                 rf"|play\s+{_THIS_ONE}\s+(?:again|once\s+more|one\s+more\s+time)"
                 rf"|(?:again\s+)?{_START}|(?:go|skip|take\s+it)\s+back\s+to\s+the\s+"
                 r"(?:beginning|start|top)(?:\s+of\s+(?:the|this)\s+(?:song|track))?"
                 r"|take\s+it\s+from\s+the\s+top)\s*$"),
    "favorite_add": c(rf"^{_LEAD}(?:(?:add|save|put)(?:\s+{_THIS})?\s+{_FAVS}|favou?rite\s+{_THIS}"
                      rf"|i\s+(?:really\s+)?(?:like|love)\s+{_THIS}[,\s]+(?:and\s+)?(?:save|keep)\s+{_THIS}|save\s+{_THIS})\s*$"),
    "favorite_other": c(rf"^{_LEAD}(?:add|save|put)\s+.+\s+{_FAVS}\s*$"),
    "help": c(rf"^{_LEAD}(?:help(?:\s+me)?|what\s+(?:can|do)\s+you\s+(?:do|understand)"
              r"|what\s+(?:can|could|should)\s+i\s+(?:say|ask|do)(?:\s+(?:to\s+)?you)?"
              r"|(?:what|which)\s+(?:are\s+the\s+)?commands(?:\s+(?:are\s+there|do\s+you\s+(?:know|have|understand)))?"
              r"|how\s+do(?:es)?\s+(?:this|it|you)\s+work)\s*$"),
}
