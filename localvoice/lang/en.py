"""English language pack — see ``base.py`` for the contract. Patterns moved
verbatim from the pre-split router."""

from __future__ import annotations

from .base import c
# Spoken tail -> mood key: a word list, not grammar, so it has a module of
# its own. Imported (not just referenced) because the pack contract in
# ``base.py`` asks the *pack* for MOOD_WORDS.
from .moods_en import MOOD_WORDS  # noqa: F401
# Spoken numbers and durations, same reasoning — see numbers_en.py.
from .numbers_en import (  # noqa: F401
    DURATION_TAIL, DURATIONS, MINUTE_WORDS, NUM_WORDS, ORDINAL_WORDS)

CODE = "en"
# The closed word lists these patterns are built from.
from .words_en import _LOCAL, _LOUDER, _ME, _PLAY, _SOFTER, COURTESY  # noqa: F401

# A volume verb after one of these is a title: "play Pump Up the Volume". The
# bare "put" is not here — "put the volume up" is the command.
_NAMED = (r"^(?!.*\b(?:play|start|listen\s+to|put\s+on)\b)"
          r"(?!.*\bput\s.*\son\s*$)")
_SOUND = r"(?:volume|music|sound|radio|stereo)"

PATTERNS = {
    # ``put`` alone (not just "put on") so the suffix form "put X on" is
    # guarded from transport words too ("put Don't Stop Me Now on").
    "is_play": c(rf"\b(?:put|{_PLAY})\b"),
    "pause_explicit": c(r"\bon\s+pause\b"),
    "pause": c(r"\b(pause|stop|halt)\b"),
    # Bare "play" resumes (like a remote's ▶), even though it's a play verb.
    # Whole sentence for the others: "Carry On Wayward Son" is a title.
    "resume_explicit": c(r"^(?:play|resume|carry\s+on|go\s+on|keep\s+playing"
                         r"|start\s+(?:playing\s+)?again)\s*$"),
    "resume": c(r"\b(resume|continue|unpause|keep\s+going)\b"),
    "next": c(r"\b(next|skip|forward)\b"),
    "prev": c(r"\b(previous|go\s+back|back)\b"),
    "vol_up": c(rf"{_NAMED}.*(?:\bup\b.{{0,12}}\bvolume|\bvolume\s+up\b"
                rf"|\b(?:turn|crank)\s+(?:up\s+(?:the\s+)?{_SOUND}"
                rf"|(?:the\s+)?{_SOUND}\s+up)\b"
                rf"|\b(?:raise|increase)\s.{{0,8}}\b{_SOUND}\b)"),
    "vol_down": c(rf"{_NAMED}.*(?:\bdown\b.{{0,12}}\bvolume|\bvolume\s+down\b"
                  rf"|\bturn\s+(?:down\s+(?:the\s+)?{_SOUND}"
                  rf"|(?:the\s+)?{_SOUND}\s+down)\b"
                  rf"|\b(?:lower|decrease|reduce)\s.{{0,8}}\b{_SOUND}\b)"),
    # Loose forms that name no control: gated on is_play in the router, so a
    # title containing them still plays (see the Italian pack).
    "vol_up_loose": c(rf"turn\s+it\s+up|louder|{_LOUDER}"),
    "vol_down_loose": c(rf"turn\s+it\s+down|quieter|softer|{_SOFTER}"),
    # Sleep timer: the captured tail must parse as a duration (see DURATIONS),
    # otherwise the phrase falls through to pause/play.
    # "pause" belongs here too: "pause in 30 minutes" used to pause now. The
    # tail must still parse as a duration, so a title can't become a timer.
    "sleep": c(r"(?:sleep|stop|pause|turn\s+off|switch\s+off"
               r"|shut\s+(?:down|off))\b.{0,20}?\bin\s+(.+)$"),
    "sleep_cancel": c(r"^(?:cancel|clear|remove)\b.{0,15}(?:sleep|timer)"),
    # Loose on purpose (mirrors the Italian style) and gated by is_play in
    # handle(), so "play What Is This Feeling" stays a play command. Also
    # covers the apostrophe-less ASR form "whats playing".
    "nowplaying": c(r"\bwhat'?s?\b.{0,10}(?:playing|song|this\b)"
                    r"|now\s+playing|who\s+(?:is\s+this|sings)"),
    # Queue management. Checked early in the router, ahead of the generic
    # play verbs, so "to the queue"/"next" never gets swallowed as part of
    # a title.
    "queue_add": c(r"\b(?:add|queue)\s+(.+?)\s+to\s+(?:the\s+)?queue\s*$"),
    "queue_insert": c(r"\bplay\s+(.+?)\s+next\s*$"),
    "queue_clear": c(r"^(?:clear|empty)\s+the\s+queue\s*$"),
    "queue_list": c(r"what'?s\s+(?:in|on)\s+the\s+queue|queue\s+list"),
    # Vague requests — see it.py for the three conditions and why the anchor
    # is one of them ("stop playing something sad" and "I don't want something
    # sad" both used to start the music), and engine/moods.py for the lookup.
    # "for" is deliberately never consumed: "for dinner" is the
    # whole tail MOOD_WORDS is asked about, not "dinner" with a stray word.
    "mood": c(rf"^(?:{_PLAY}\s+(?:me\s+)?)?"
              r"(?:some|a\s+bit\s+of|a\s+little|something|anything"
              r"|music|songs|tunes)"
              r"(?:\s+(?:music|songs))?"
              # A trailing "music"/"songs" is part of the phrasing, not of the
              # mood: "some upbeat music" asks for `upbeat`. Lazy plus an
              # optional tail-noun, so a multi-word mood ("for studying")
              # still backtracks its way to the whole thing.
              r"\s+(.+?)(?:\s+(?:music|songs|tunes))?\s*$"),
    # The whole phrase, politeness aside — see it.py. As a prefix it caught
    # "another song", which is skip-this-track. And no "next one": same
    # reason, and it would have shadowed the transport pattern outright.
    "mood_another": c(r"^(?:no[,\s]+)?(?:another(?:\s+one)?"
                      r"|something\s+else|change\s+it|not\s+this\s+one"
                      r")\s*$"),
    # Favorites & radio (LMS core feature — see engine/actions.py).
    "favorites": c(r"\b(?:play|put\s+on|start)\s+(?:my\s+)?favou?rites\b"),
    "radio": c(r"\bplay\s+(?:the\s+)?radio\s+(.+)$"),
    "choose_number": c(r"(?:play|choose|pick|put\s+on)?\s*(?:the\s+)?number\s+([a-z0-9]+)\s*$"),
    # "the 2" and ordinals: "the second", "play the second one/song"
    "choose_article": c(r"(?:play|choose|pick|put\s+on)?\s*the\s+([a-z0-9]+)"
                        r"(?:\s+(?:one|song|track|option))?\s*$"),
    # The answer to a yes/no offer (see ConversationState._offer). Both are
    # read ONLY while an offer is open, and both are anchored to the whole
    # sentence: «no» is a word people say to a hi-fi for other reasons, and a
    # one-word title would otherwise stop being searched for.
    "yes": c(r"^(?:yes|yeah|yep|sure|ok(?:ay)?|go\s+ahead|please\s+do"
             r"|yes\s+please)\s*$"),
    "no": c(r"^(?:no|nope|never\s+mind|forget\s+it)\s*$"),
    # The play verb stays inside the capture — see it.py for why.
    "local_prefix": c(rf"{_LOCAL}\s+(.+)$"),
    "local_suffix": c(rf"(\b(?:play|put\s+on|start)\s+.+?)\s+{_LOCAL}\s*$"),
    # ``\b`` in front — see it.py.
    "service": r"\b(?:from {s}|on {s}|with {s})\s+(.+)$",
    # "play X on Qobuz" — see it.py for why the suffix form exists at all.
    # ``put`` stands without its particle here, and only here: "put Dark Side
    # on Spotify" splits the two words the ``service`` form keeps together.
    "service_suffix": r"(\b(?:play|put|start|listen\s+to)\s+.+?)\s+"
                      r"(?:from|on|with) {s}\s*$",
    "albums_list": c(r"(?:which|what).{0,12}albums?.{0,16}(?:by|of|from)\s+(.+)$"),
    "toptracks": c(r"(?:top\s+tracks|best\s+(?:songs|tracks)|most\s+(?:played|listened)"
                   r"|which\s+songs).*?(?:by|of|from)\s+(.+)$"),
    "name_pick": c(r"(?:(?:i\s+want\s+to\s+(?:hear|listen\s+to)|play|choose"
                   r"|pick|put\s+on|start)\s+)?(.+)$"),
    "album": c(rf"\b{_PLAY}\s+{_ME}(?:(?:the\s+)?album"
               # The noun with its article: "play Record Shop" is a title.
               r"|the\s+(?:record(?!\s+player)|cd|lp))\s+(.+)$"
               # "put the album X on", "put the X album on". "The White Album"
               # is what it is called, and stays whole.
               r"|^put\s+(?:the\s+)?(?:album|record|cd|lp)\s+(.+?)\s+on\s*$"
               r"|^put\s+(?!the\s+(?:(?:white|black|blue|red)\s+)?album\b)"
               r"(.+?)\s+(?:album|record)\s+on\s*$"),
    "playlist": c(rf"\b{_PLAY}\s+{_ME}(?:the\s+)?playlist\s+(.+)$"),
    # Only "by" for songs/tracks: "songs of/from" collide with real titles
    # ("Songs from the Wood", "Songs of Innocence").
    # The quantifier is open — see it.py for what one missing partitive costs.
    "artist": c(rf"\b{_PLAY}\s+{_ME}"
                r"(?:(?:some\s+|the\s+|a\s+(?:little\s+)?bit\s+of\s+)?"
                r"music\s+(?:by|of|from)"
                r"|the\s+artist"
                r"|(?:all\s+)?(?:the\s+|some\s+|a\s+few\s+)?"
                r"(?:songs?|tracks?)\s+by)\s+(.+)$"),
    # ``\b``: "play" is also the end of "replay".
    "generic_play": c(rf"\b{_PLAY}\s+{_ME}(.+)$"),
    # Suffix form: "put Dark Side of the Moon on"
    "generic_play_suffix": c(rf"^put\s+{_ME}(.+?)\s+on\s*$"),
    # Kid-safe: anchored on the verb at string start, so a title containing
    # the word ("play Block Rockin' Beats") still routes as a play.
    # Politeness is not part of the name — see it.py.
    "block_add": c(r"^block\s+(.+?)\s*$"),
    "block_remove": c(r"^unblock\s+(.+?)\s*$"),
    "block_list": c(r"^(?:(?:what|which)\s+(?:songs?|tracks?)\s+(?:are|is)\s+blocked|"
                    r"what'?s\s+blocked|list\s+(?:the\s+)?blocked)"),
}


#: Single-word play verbs, for repairing a mis-heard one
#: (``parsing.repair_play_verb``). "put on" and "listen to" are two
#: words and are deliberately out.
PLAY_VERBS = ("play", "start")
