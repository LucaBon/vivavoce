"""The everyday commands about how the music plays, not which: shuffle, repeat,
start over, keep this one, and what there is to say.

Each needs a capability a backend may not have, and the router asks before it
calls (``ConversationState._unable``). A system that has the feature and says
no this time — MusicAssistant in dynamic mode — is not one that failed to
answer, and is told apart here.
"""

from __future__ import annotations

from typing import Optional

from guard import Guard
from matching import GATE, ActionResult, _label, unreachable
from messages import msg
from player.capabilities import supports
from player.errors import PlayerError, PlayerRefused
from transport import refused


def _setting(act, done: str) -> ActionResult:
    try:
        act()
    except PlayerRefused:
        return refused()
    except PlayerError:
        return unreachable()
    return ActionResult(msg(done), ok=True)


def shuffle(lms, on: bool) -> ActionResult:
    return _setting(lambda: lms.shuffle(on), "shuffle_on" if on else "shuffle_off")


def repeat(lms, mode: str) -> ActionResult:
    """``mode``: ``"one"``, ``"all"`` or ``"off"``."""
    return _setting(lambda: lms.repeat(mode), f"repeat_{mode}")


def restart(lms) -> ActionResult:
    """The track playing now, from its beginning — and playing, if it was
    paused: nobody asks for the beginning of a silence."""
    try:
        info = lms.status_info() or {}
        if info.get("mode") == "stop" or not info.get("title"):
            return ActionResult(msg("nothing_playing"), ok=True)
        lms.seek(0)
        if info.get("mode") == "pause":
            lms.resume()
    except PlayerRefused:
        return refused()
    except PlayerError:
        return unreachable()
    return ActionResult(msg("restarted"), ok=True)


def add_favorite(lms, *, guard: Optional[Guard] = None) -> ActionResult:
    """Save the track playing now among the favourites. It changes somebody's
    library, so: this track only, once, and never one kid-safe would not play.
    What is saved is what was just read, not whatever plays a moment later."""
    try:
        playing = lms.now_playing_info() or {}
        if playing.get("mode") == "stop" or not playing.get("title"):
            return ActionResult(msg("nothing_playing"), ok=True)
        if guard and guard.blocks_item(playing):
            return ActionResult(msg("blocked"), ok=False, kind=GATE)
        outcome = lms.favorites_add(playing)
    except PlayerRefused:
        return ActionResult(msg("favorite_unsavable"), ok=False, kind=GATE)
    except PlayerError:
        return unreachable()
    if outcome == "unsavable":
        return ActionResult(msg("favorite_unsavable"), ok=False, kind=GATE)
    key = "favorite_exists" if outcome == "exists" else "favorite_added"
    terms = [playing[k] for k in ("title", "artist") if playing.get(k)]
    return ActionResult(msg(key, name=_label(playing)), ok=True, terms=terms)


#: What the help offers, and what each needs. Few on purpose: it is read aloud.
HELP = (("search", "help_play"), (None, "help_pause"), (None, "help_next"),
        (None, "help_now"), ("shuffle", "help_shuffle"),
        ("favorites_add", "help_favorite"), ("sleep_timer", "help_sleep"))


def what_to_say(lms) -> ActionResult:
    """A few sentences that work on this system, and no other."""
    said = [msg(key) for needs, key in HELP if needs is None or supports(lms, needs)]
    return ActionResult(msg("help", listing=", ".join(said)), ok=True)
