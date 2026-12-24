"""Italian language pack — the reference implementation of the contract in
``base.py``. Patterns moved verbatim from the pre-split router."""

from __future__ import annotations

from .base import c
# Spoken tail -> mood key: a word list, not grammar, so it has a module of
# its own. Imported (not just referenced) because the pack contract in
# ``base.py`` asks the *pack* for MOOD_WORDS.
from .moods_it import MOOD_WORDS  # noqa: F401
# Spoken numbers and durations, same reasoning — see numbers_it.py.
from .numbers_it import (  # noqa: F401
    DURATION_TAIL, DURATIONS, MINUTE_WORDS, NUM_WORDS, ORDINAL_WORDS)

CODE = "it"
# The closed word lists these patterns are built from.
from .words_it import _DI, _LOCAL, _LOUDER, _PLAY, _SOFTER, COURTESY  # noqa: F401

# One entry per routing step; the handle() flow is identical across languages.
# ``service`` is a template expanded per streaming service name.
PATTERNS = {
    "is_play": c(rf"\b{_PLAY}\b"),
    "pause_explicit": c(r"\bin\s+pausa\b"),
    # «smetti» and the rest are anchored or finished by what they stop: this
    # step also sees bare titles, and «Basta un poco di zucchero» is one.
    # «spegni la luce» is not about the music either.
    "pause": c(r"\b(?:pausa|ferma|stop|smetti(?:la)?)\b"
               r"|^(?:(?:ok|e|ora|adesso|dai|allora|per\s+favore)[,\s]+)*"
               r"(?:interrompi\w*\b|fermati\b"
               r"|(?:basta(?:\s+(?:con|di))?|spegni(?:ti)?)"
               r"(?:\s+(?:tutto|cos[iì]|ora|adesso|suonare|in\s+\w+"
               r"|(?:la\s+|lo\s+|il\s+|l['’]\s*)?"
               r"(?:musica|radio|stereo|impianto|canzone|brano)\b.*))?\s*$)"),
    # Bare "play" always resumes, even though it is also a play verb.
    "resume_explicit": c(r"^play\s*$"),
    "resume": c(r"\b(riprendi|riparti|continua|play)\b"),
    "next": c(r"\b(success|prossim|avanti|salta)"),
    "prev": c(r"\b(precedent|indietro|torna)"),
    # Never behind a play verb: «metti Alza il volume» names a record. The
    # lookahead and not the router's gate, because fr/es let «mets le son
    # plus fort» through here, play verb and all.
    "vol_up": c(rf"^(?!.*\b{_PLAY}\b).*\b(?:alza|aumenta)\b.{{0,12}}"
                r"\b(?:volume|musica|suono|audio|radio|stereo)\b"
                rf"|^(?:{_PLAY}\s+)?il\s+volume\s+pi[uù]\s+(?:alto|forte)\s*$"),
    "vol_down": c(rf"^(?!.*\b{_PLAY}\b).*\b(?:abbassa|diminuisci)\b.{{0,12}}"
                  r"\b(?:volume|musica|suono|audio|radio|stereo)\b"
                  rf"|^(?:{_PLAY}\s+)?il\s+volume\s+pi[uù]\s+(?:basso|piano)\s*$"),
    # Loose forms that name no control: gated on is_play in the router, or
    # «metti Più Forte di Sempre» raised the volume instead of playing it.
    "vol_up_loose": c(rf"pi[uù] forte|{_LOUDER}"),
    "vol_down_loose": c(rf"pi[uù] piano|{_SOFTER}"),
    # Sleep timer: the captured tail must parse as a duration (see DURATIONS),
    # otherwise the phrase falls through to pause/play.
    # "pausa" belongs here too: «metti in pausa tra 30 minuti» used to reach
    # pause_explicit and pause immediately. The tail must still parse as a
    # duration, so a title can't be mistaken for a timer.
    "sleep": c(r"(?:spegni(?:ti)?|ferma(?:ti)?|stop|pausa"
               r"|smetti(?:la)?|basta|interrompi)\b.{0,20}?"
               r"\b(?:tra|fra)\s+(.+)$"),
    "sleep_cancel": c(r"^(?:annulla|cancella|togli)\b.{0,15}"
                      r"(?:spegnimento|timer|sleep)"),
    "nowplaying": c(r"(cosa|che).{0,8}(suona|canzone|ascolt)"),
    # Queue management. Checked early in the router, ahead of the generic
    # play verbs, so "alla coda"/"dopo questa" never gets swallowed as part
    # of a title.
    "queue_add": c(r"\b(?:aggiungi|metti(?:mi)?)\s+(.+?)\s+(?:alla|in)\s+coda\s*$"),
    "queue_insert": c(r"\bmetti(?:mi)?\s+(.+?)\s+dopo\s+(?:questa|questo)"
                     r"(?:\s+canzone|\s+brano)?\s*$"),
    "queue_clear": c(r"^(?:svuota|pulisci|cancella)\s+la\s+coda\s*$"),
    "queue_list": c(r"(?:cosa|che).{0,4}(?:c['’]è|ce)\s+in\s+coda"
                    r"|(?:cosa|che).{0,10}\bsuona\s+dopo\b"
                    r"|coda\s+di\s+riproduzione"),
    # Vague requests (see engine/moods.py). Three things have to hold at once,
    # and the third was learned the hard way — a marker noun plus a mood word
    # is NOT a request to play anything:
    #   1. the phrase is ANCHORED at the start. Without ^, «ferma la musica
    #      classica» carried a marker ("la musica") and a mood word
    #      ("classica"), so a phrase asking to STOP the music started it — and
    #      the step sits above the transport block, so it won a pause that used
    #      to work. Same for «togli / spegni / basta con / non voglio …», and
    #      for «blocca musica triste», which on a build without kid-safe played
    #      exactly what a parent was trying to forbid;
    #   2. the marker noun follows immediately, which is what keeps an
    #      identified request identified: «metti l'album Musica Leggera» and
    #      «riproduci la playlist Musica Rilassante» name what they want, and
    #      "l'album"/"la playlist" is not a marker, so they never get here;
    #   3. the tail has to BE a whole MOOD_WORDS entry. «metti la musica di
    #      Vasco Rossi» clears 1 and 2 and fails here, which is the point.
    "mood": c(rf"^(?:{_PLAY}\s+(?:su\s+)?)?"
              r"(?:qualcosa|della\s+musica|delle\s+canzoni|la\s+musica"
              r"|musica|canzoni"
              r"|un\s+po['’]?|del|dello|dell['’]|dei)"
              # Only "di" is eaten, never "da": half the vocabulary is a "da"
              # phrase that means something as a unit («musica da cena», «da
              # ballare»), and swallowing the preposition left the table
              # looking for "cena" — a word nobody says on its own.
              r"(?:\s+di)?\s+(.+)$"),
    # "un'altra" only means anything while a mood is open (the router gates
    # it), so it can't shadow a pick or a transport command the rest of the
    # time. It has to be the WHOLE phrase (its courtesy is gone
    # by now): left as a prefix it caught «cambia canzone» and «un'altra canzone», which mean
    # skip-this-track — the very thing the comment claimed to be excluding by
    # leaving «la prossima» out.
    "mood_another": c(r"^(?:no[,\s]+)?(?:"
                      r"un['\u2019]?\s*altra|un['\u2019]?\s*altro"
                      r"|qualcos['\u2019]?\s*altro"
                      r"|cambia(?:la|\s+musica|\s+genere)?"
                      r"|prova\s+un['\u2019]?\s*altra"
                      r")(?:\s+dai)?\s*$"),
    # Favorites & radio (LMS core feature — see engine/actions.py).
    "favorites": c(rf"\b{_PLAY}\s+(?:i\s+(?:miei\s+)?)?preferiti\b"),
    "radio": c(r"\bmetti(?:mi)?\s+(?:la\s+)?radio\s+(.+)$"),
    "choose_number": c(rf"(?:{_PLAY}|scegli|voglio)?\s*(?:(?:la|il)\s+)?"
                       r"numero\s+([a-z0-9]+)\s*$"),
    # "la 2" and ordinals: "la seconda", "metti la seconda canzone"
    "choose_article": c(rf"(?:{_PLAY}|scegli|voglio)?\s*(?:la|il)\s+([a-z0-9ªº°]+)"
                        r"(?:\s+(?:canzone|brano|opzione))?\s*$"),
    # The answer to a yes/no offer (see ConversationState._offer). Both are
    # read ONLY while an offer is open, and both are anchored to the whole
    # sentence: «no» is a word people say to a hi-fi for other reasons, and a
    # one-word title would otherwise stop being searched for.
    "yes": c(r"^(?:s[i\u00ec]|certo|va\s+bene|ok(?:ay)?|d['\u2019]accordo"
             r"|perch[e\u00e9]\s+no)\s*$"),
    "no": c(r"^(?:no|lascia\s+stare|niente|non\s+importa)\s*$"),
    # Neither half swallows the play verb: the capture is the whole request
    # minus the source phrase, and the router re-reads it with the album /
    # playlist / artist / generic patterns, all of which are anchored on that
    # verb. Eating it here is what made «dalla mia musica metti canzoni dei
    # Pink Floyd» and «da qobuz metti …» reach the generic song search alone.
    "local_prefix": c(rf"{_LOCAL}\s+(.+)$"),
    "local_suffix": c(rf"(\b{_PLAY}\s+.+?)\s+{_LOCAL}\s*$"),
    # ``\b`` in front, and it is not decoration: without it ``re.search``
    # found the preposition inside the word before it, so «metti Anaconda
    # Titoli» carried a "da " a listener never said and the rest of the title
    # went to TIDAL as the request. Every pack has the same shape and the same
    # fix.
    "service": r"\b(?:da {s}|su {s}|con {s})\s+(.+)$",
    # The same override said the other way round — «metti X da Qobuz» — which
    # is where the naming goes when the sentence is spoken rather than typed,
    # and the only shape the prefix form cannot read. Without it the phrase
    # fell through to the source selector and was answered by the DEFAULT
    # service, so naming a service out loud did nothing at all. Paired with
    # ``service`` exactly as ``local_suffix`` is paired with ``local_prefix``,
    # verb and all: a title is not a command, and «X da Qobuz» on its own
    # reaches no play branch either.
    "service_suffix": r"(\b" + _PLAY + r"\s+.+?)\s+(?:da|su|con) {s}\s*$",
    "albums_list": c(rf"(?:quali|che).{{0,12}}album.{{0,4}}\b{_DI}(.+)$"),
    "toptracks": c(r"(?:quali.{0,10}brani|top tracks|brani.{0,15}ascoltati)"
                   rf".*?\b{_DI}(.+)$"),
    "name_pick": c(rf"(?:(?:{_PLAY}|scegli|voglio)\s+)?(.+)$"),
    # ``\b`` in front of every verb: "metti" is also the end of «smetti».
    # «il disco» only with its article: «metti Disco Inferno».
    "album": c(rf"\b{_PLAY}\s+(?:l['’]?\s*album|il\s+(?:disco|cd|vinile))"
               r"\s+(.+)$"),
    "playlist": c(rf"\b{_PLAY}\s+la\s+playlist\s+(.+)$"),
    # Plural only ("canzoni/brani"): "metti la canzone del sole" is a song
    # title (Battisti), not an artist request.
    #
    # The quantifier in front of the noun is open on purpose. Listing only the
    # definite article made «metti delle canzoni di X» — an ordinary way to ask
    # — fall through to the generic branch, where "delle canzoni di X" is read
    # as a TITLE: nothing matches it, and a service that trusts its own ranking
    # plays whatever came back first. One partitive missing from this list is
    # the whole distance between an artist's music and a stranger's song.
    #
    # «Qualcosa di X» and «una canzone di X» are not here: a record may be
    # called that («Qualcosa di grande»), so ``engine/artists.py`` looks for
    # one before it plays the artist. Same in every pack.
    "artist": c(rf"\b{_PLAY}\s+"
                r"(?:(?:la\s+|della\s+|un\s+p[oò]['’]?\s*(?:di|della)\s+)?"
                rf"musica\s+{_DI}"
                r"|l['’]?\s*artista\s+"
                r"|(?:tutte\s+le\s+|le\s+|i\s+|delle\s+|dei\s+"
                r"|un\s+p[oò]['’]?\s*di\s+)?(?:canzoni|brani|pezzi)\s+"
                rf"{_DI}|qualche\s+(?:canzone|brano|pezzo)\s+"
                rf"{_DI})(.+)$"),
    "generic_play": c(rf"\b{_PLAY}\s+(.+)$"),
    # Kid-safe: anchored on the verb at string start, so a title containing
    # the word ("metti Block Rockin' Beats") still routes as a play.
    "block_add": c(r"^blocca\s+(.+?)\s*$"),
    "block_remove": c(r"^sblocca\s+(.+?)\s*$"),
    "block_list": c(r"^(?:(?:quali|che)\s+(?:brani|canzoni)\s+sono\s+bloccat|"
                    r"cosa\s+(?:è|e)\s+bloccat|lista\s+(?:dei\s+)?bloccat)"),
}


#: Verbi di play in una parola sola, per la riparazione del verbo mal
#: sentito (``parsing.repair_play_verb``). Solo forme singole: «fai
#: partire» non si ripara da un token solo, e va bene così.
PLAY_VERBS = ("metti", "mettimi", "rimetti", "riproduci", "suona")
