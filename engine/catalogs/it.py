"""Italian message catalog — the reference wording.

Every string the product says out loud in Italian, keyed by id. The
contract is in ``__init__.py``: a module here declares ``CODE`` and
``MESSAGES`` and the registry finds it by itself.
"""

from __future__ import annotations

CODE = "it"
MESSAGES = {
    # -- shared errors / gates ---------------------------------------------
    "err_unreachable":
        "Non riesco a contattare l'impianto in questo momento. Riprova tra poco.",
    "err_unreachable_service":
        "Non riesco a contattare {service} in questo momento. Riprova tra poco.",
    "err_busy":
        "Sto ancora rispondendo alla frase precedente. Riprova tra poco.",
    # -- what this system cannot do ----------------------------------------
    # Declared by the backend and asked before anything is offered (see
    # player/protocols.py). A sentence somebody can act on, instead of the
    # AttributeError three frames down that used to come out as «non riesco
    # a contattare l'impianto» — a lie about a hi-fi that is answering.
    "no_search":
        "Questo impianto non sa cercare la musica: posso comandare quello "
        "che sta suonando.",
    "no_local_library": "Questo impianto non ha una libreria locale.",
    "no_favorites": "Questo impianto non tiene preferiti.",
    "no_moods": "Questo impianto non sa sfogliare per genere o per anno.",
    "no_sleep_timer": "Questo impianto non ha un timer di spegnimento.",
    "no_rooms":
        "Questo impianto ha un solo lettore, quindi non posso scegliere la "
        "stanza.",

    "blocked":
        "Questa canzone c'è, ma è nella lista dei brani bloccati, quindi non "
        "posso metterla.",
    "not_owner": "Solo il genitore può cambiare la lista dei brani bloccati.",
    # A streaming request that never reached a search: the plugin is
    # installed but logged out (see LMSClient.can_search). Saying "non ho
    # trovato nessun brano" here is a lie about the music library — nobody
    # was asked. Both name the fix, because it is one the user can act on.
    "service_offline":
        "{service} non \u00e8 collegato. Apri le impostazioni di {system} e "
        "rifai l'accesso.",
    "no_service_online":
        "Nessun servizio di streaming \u00e8 collegato. Apri le impostazioni "
        "di {system} e rifai l'accesso.",

    # A row the library HAS and cannot play. A streaming plugin imports its
    # favourites INTO the LMS library: the row answers a local search, carries a
    # library id and queues without complaint, and its audio is still
    # ``tidal://`` — silent for as long as the plugin is logged out. Naming the
    # service is the whole point of the sentence: "I didn't find it" would be a
    # lie about the library, and "it won't play" would leave nobody anything to
    # do about it. The offer that follows is put together in
    # ``sources.SourceChoice``, which is where a request finds out which other
    # service is connected.
    "local_import_offline":
        "Quello che ho di {query} nella tua musica arriva da {service}, che "
        "non \u00e8 collegato.",
    "service_not_connected": "{service} non \u00e8 collegato.",
    "player_not_connected": "Il lettore non risponde: \u00e8 spento o scollegato.",
    "offer_play_from": "Vuoi che la metta da {service}?",
    # The two buttons the web app puts under an offer, and the words it
    # sends when one is tapped: they have to be answers the language pack's
    # ``yes``/``no`` patterns actually parse, because tapping is typing.
    "offer_yes": "S\u00ec",
    "offer_no": "No",
    "offer_declined": "Va bene.",

    # -- labels / list read-outs -------------------------------------------
    "generic_track": "brano",
    "label_title_artist": "{title} di {artist}",
    "enum_item": "{n}: {name}",
    "didyoumean": "Ne ho diversi per {query}. {listing}. Quale metto?",

    # -- play (streaming) ----------------------------------------------------
    "ask_title": "Non ho capito il titolo. Puoi ripetere?",
    "no_track_found": "Non ho trovato nessun brano per {title}.",
    "no_track_by": "Non ho trovato {title} di {artist}.",
    "no_track_by_offer": "Non ho {query} di {artist}. Ho questi: {listing}. Quale metto?",
    "playing": "Riproduco {name}.",
    "playing_by": "Riproduco {name} di {artist}.",
    "album_not_found": "Non ho trovato l'album {album}.",
    "playing_track_from_album": "Riproduco {title} dall'album {album}.",
    "track_not_in_album":
        "Non ho trovato {title} nell'album {album}; riproduco l'album.",
    "playing_album": "Riproduco l'album {album}.",
    "ask_album": "Non ho capito quale album. Puoi ripetere?",
    "ask_artist": "Non ho capito l'artista. Puoi ripetere?",
    "artist_not_found": "Non ho trovato l'artista {artist}.",
    "artist_unplayable": "Non riesco a riprodurre l'artista {artist}.",
    "playing_artist": "Riproduco la musica di {artist}.",
    "ask_playlist": "Non ho capito quale playlist. Puoi ripetere?",
    "playlist_not_found": "Non ho trovato la playlist {name}.",
    "playing_playlist": "Riproduco la playlist {name}.",

    # -- queue (add to end / play next) --------------------------------------
    "queued": "Ho aggiunto {name} alla coda.",
    "queued_by": "Ho aggiunto {name} di {artist} alla coda.",
    "queued_next": "Metto {name} subito dopo questa.",
    "queued_next_by": "Metto {name} di {artist} subito dopo questa.",
    "queued_artist": "Ho aggiunto la musica di {artist} alla coda.",
    "queued_next_artist": "Metto la musica di {artist} subito dopo questa.",
    "playing_track_from_album_queued":
        "Ho aggiunto {title} dall'album {album} alla coda.",
    "playing_track_from_album_queued_next":
        "Metto {title} dall'album {album} subito dopo questa.",
    "track_not_in_album_queued":
        "Non ho trovato {title} nell'album {album}; ho aggiunto l'album alla coda.",
    "track_not_in_album_queued_next":
        "Non ho trovato {title} nell'album {album}; metto l'album subito dopo questa.",
    "playing_album_queued": "Ho aggiunto l'album {album} alla coda.",
    "playing_album_queued_next": "Metto l'album {album} subito dopo questa.",
    "playing_local_album_queued":
        "Ho aggiunto l'album {title} alla coda dalla tua musica.",
    "playing_local_album_queued_next":
        "Metto l'album {title} dalla tua musica subito dopo questa.",
    "playing_local_queued": "Ho aggiunto {title} alla coda dalla tua musica.",
    "playing_local_queued_next": "Metto {title} dalla tua musica subito dopo questa.",
    "queue_cleared": "Coda svuotata.",
    "queue_empty": "La coda è vuota.",
    "queue_list": "In coda: {listing}.",

    # -- favorites & radio ----------------------------------------------------
    "favorites_empty": "Non hai preferiti salvati.",
    "playing_favorites": "Riproduco i preferiti.",
    "ask_radio": "Quale radio?",
    "radio_not_found":
        "Non ho trovato una radio chiamata {name} tra i tuoi preferiti.",
    "playing_radio": "Metto la radio {name}.",

    # -- moods (vague requests — see engine/moods.py) -------------------------
    # Nothing was named, so nothing can be betrayed by the choice — but the
    # choice has to be said out loud, and taken back if it misses.
    #
    # The two misses deliberately do NOT quote the request back. The spoken
    # tail is whatever the listener said, and half the vocabulary already
    # carries its own preposition: "per cena" in a frame ending in "per"
    # reads «Ho finito le idee per per cena». There is no frame that survives
    # every tail, and echoing adds nothing they did not just say.
    "playing_mood_genre": "Ho messo un po' di {genre}{tag}. Se non va, dimmi un'altra.",
    "playing_mood_playlist":
        "Ho messo la playlist {name}{tag}. Se non va, dimmi un'altra.",
    # A decade resolves to ONE year, not to the decade: that is what actually
    # started, so that is what gets said (see engine/moods.py).
    "playing_mood_year":
        "Ho messo qualcosa del {year}{tag}. Se non va, dimmi un'altra.",
    "mood_not_found": "Non ho trovato niente che vada bene nella tua musica.",
    "mood_exhausted": "Ho finito le idee. Prova a dirmi un genere.",

    # -- transport / info ----------------------------------------------------
    "paused": "In pausa.",
    "resumed": "Riprendo la riproduzione.",
    "next_track": "Brano successivo.",
    "previous_track": "Brano precedente.",
    "volume_up": "Volume alzato.",
    "volume_down": "Volume abbassato.",
    "volume_set": "Volume a {level}.",
    "volume_range": "Il volume va da 0 a 100.",
    "ask_sleep": "Non ho capito tra quanti minuti spegnere. Puoi ripetere?",
    "sleep_set": "Va bene, spengo tra {minutes} minuti.",
    "sleep_set_one": "Va bene, spengo tra un minuto.",
    "sleep_set_seconds": "Va bene, spengo tra {seconds} secondi.",
    "sleep_too_long": "\u00c8 troppo: posso spegnere al massimo tra {max} minuti.",
    "sleep_cancelled": "Timer di spegnimento annullato.",
    "nothing_playing": "Al momento non sta suonando niente.",
    # Spoken media (T5.4/T5.6): the relative seek and the audiobooks.
    "seek_forward": "Avanti di {span}.",
    "seek_back": "Indietro di {span}.",
    "span_seconds": "{n} secondi",
    "span_minutes": "{n} minuti",
    "span_one_minute": "un minuto",
    "ask_seek": "Non ho capito di quanto spostarmi. Puoi ripetere?",
    "no_seek": "Questo impianto non sa spostarsi dentro un brano.",
    "no_speed": "La velocità di lettura si cambia dall'app: da qui ancora non posso.",
    "book_playing": "Metto l'audiolibro {title}.",
    "book_playing_by": "Metto l'audiolibro {title} di {author}.",
    "book_did_you_mean": "Intendi l'audiolibro {title}?",
    "book_did_you_mean_by": "Intendi l'audiolibro {title} di {author}?",
    "no_book_found": "Non ho trovato nessun audiolibro per {title}.",
    "book_no_audio": "{title} non ha niente da ascoltare: forse è solo un e-book.",
    "book_resumed": "Riprendo \"{title}\" a {position} dall'inizio.",
    "book_from_start":
        "Non riesco a riprendere \"{title}\" da {position}: "
        "questo impianto lo fa ripartire dall'inizio.",
    # How far in a resumed book starts, as the phrase above says it.
    "resume_one_minute": "un minuto",
    "resume_minutes": "{n} minuti",
    "resume_one_hour": "un'ora",
    "resume_hours": "{n} ore",
    "resume_hours_minutes": "{hours} e {minutes}",
    # Chapters (T5.6): where the book is, and moving through it.
    "chapter_now": "Sei al capitolo {n} di {total}.",
    "chapter_now_titled": "Sei al capitolo {n} di {total}, \"{title}\".",
    "chapter_playing": "Capitolo {n} di {total}.",
    "chapter_playing_titled": "Capitolo {n} di {total}, \"{title}\".",
    "chapter_first": "Sei già al primo capitolo.",
    "chapter_last": "Sei già all'ultimo capitolo.",
    "chapter_file_start":
        "Non sono riuscito ad arrivare al capitolo {n}: riparto dall'inizio del file.",
    "no_seek_chapter": "Questo impianto non sa saltare a un capitolo che inizia a metà di un file.",
    "chapter_unplaceable": "Non so dove inizia quel capitolo nei file del libro.",
    "no_book_playing": "Al momento non sta suonando un audiolibro messo da me.",
    "now_playing": "Sta suonando {title}.",
    "now_playing_by": "Sta suonando {title} di {artist}.",
    "paused_on": "\u00c8 in pausa su {title}.",
    "paused_on_by": "\u00c8 in pausa su {title} di {artist}.",

    # -- lists -> numbered choice -------------------------------------------
    "which_artist": "Di quale artista?",
    "no_tracks_for": "Non ho trovato brani per {artist}.",
    "top_tracks": "Ecco i brani più ascoltati di {artist}. {listing}. Quale metto?",
    "no_open_list":
        "Prima chiedimi un elenco, ad esempio: quali sono i brani di Pink Floyd.",
    "pick_range": "Scegli un numero da 1 a {n}.",

    # -- local library --------------------------------------------------------
    "ask_query": "Non ho capito cosa mettere. Puoi ripetere?",
    "local_not_found": "Non ho trovato {query} nella tua musica.",
    "playing_local_album": "Riproduco l'album {title} dalla tua musica.",
    "playing_local": "Riproduco {title} dalla tua musica.",
    "local_no_artist": "Non ho {artist} nella tua musica.",
    "local_no_albums": "Non ho trovato album di {artist}.",
    "local_albums": "Di {artist} ho: {listing}. Quale metto?",

    # -- kid-safe blocklist ---------------------------------------------------
    "ask_block": "Non ho capito cosa bloccare. Puoi ripetere?",
    "already_blocked": "{term} è già nella lista dei brani bloccati.",
    "blocklist_save_error":
        "Non riesco a salvare la lista in questo momento. Riprova tra poco.",
    "settings_save_error":
        "Non riesco a salvare le impostazioni in questo momento. "
        "Riprova tra poco.",
    "block_added": "Ok, ho bloccato {term}.",
    "ask_unblock": "Non ho capito cosa sbloccare. Puoi ripetere?",
    "not_in_blocklist": "{term} non è nella lista dei brani bloccati.",
    "blocklist_update_error":
        "Non riesco ad aggiornare la lista in questo momento. Riprova tra poco.",
    "block_removed": "Ok, ho sbloccato {term}.",
    "blocklist_empty": "La lista dei brani bloccati è vuota.",
    "blocklist_listing": "Brani bloccati: {terms}.",

    # -- web router (localvoice) ---------------------------------------------
    # Source tag appended to a play confirmation: with three sources (local,
    # TIDAL, Qobuz) the reply must say which one answered.
    "from_service": " da {service}",
    "from_local": " dalla tua musica",
    # Room tag appended when a command targets another player («… in cucina»):
    # {room} is the player's LMS name, spoken as-is.
    "in_room": " in {room}",
    # The room was heard and then overruled: the library says these words name
    # a record, not a place. Only Pro ever gets this — without it the room
    # would have been refused anyway, so there is nothing to explain. It has to
    # be said out loud for the reason T2.7a exists: a room the listener spoke
    # cannot just disappear from the answer, or a wrong guess is invisible
    # exactly where it costs the most.
    "read_as_title": " — l'ho preso come titolo, quindi suona qui",
    # Same situation, no Pro. Its own key rather than the shared
    # ``pro_required`` — which also answers kid-safe — because this reply has
    # three jobs that a generic Pro wall cannot do.
    #
    # It NAMES THE ROOM, and that is the load-bearing part: a room name is
    # only ever a guess about what the words meant, so saying it out loud is
    # what makes a wrong guess visible. «metti breakfast in america» on a
    # system with a player called «America» answers «per farlo in America
    # serve Pro» — and the listener knows instantly what went wrong, where the
    # generic string hid it completely.
    #
    # It offers the one-turn way out, which is what makes refusing cheap for
    # whoever is talking: a dead end becomes a retry.
    #
    # «farlo»/«lo faccio», not «metterlo»: this fires BEFORE routing, so
    # nobody knows yet whether the phrase was a play or a pause, and the
    # sentence has to hold for both. Two short sentences on purpose — the
    # reply is read aloud.
    "room_needs_pro":
        "Per farlo in {room} serve Pro. "
        "Dillo senza la stanza e lo faccio qui.",
    # La stanza da cui arriva il comando (un satellite in cucina), che è un
    # campo e non parole dette: se non risolve non si ripiega sul lettore di
    # default, perché far partire la musica in salotto quando qualcuno ha
    # parlato in cucina è l'azione sbagliata che questa feature esiste per
    # evitare. Nomina la stanza e il rimedio, e dice anche l'altra causa
    # probabile: un lettore spento non è una stanza in cui si è.
    # {rooms}: the players a spoken room could be, by their full names.
    "room_ambiguous":
        "Quale: {rooms}? "
        "Ripeti il comando con il nome intero della stanza.",
    "room_unknown":
        "Non ho nessun lettore che si chiami {room}, o non è collegato. "
        "Controlla i nomi dei lettori.",
    "heard_nothing": "Non ho sentito niente.",
    "router_fallback":
        "Non ho capito. Prova con: riproduci, metti l'album, dalla mia musica, "
        "oppure quali album ho di.",
    "internal_error": "Errore interno: {error}",
    "pro_required":
        "Questa è una funzione Pro: si attiva dalle impostazioni della pagina.",

    # -- everyday commands and the fixed volume (engine/everyday.py) ---------
    "err_refused": "L'impianto ha risposto di no: questo adesso non si può fare.",
    "no_shuffle": "Questo impianto non ha la riproduzione casuale.",
    "no_repeat": "Questo impianto non sa ripetere i brani.",
    "no_mute": "Questo impianto non ha il muto. Per il silenzio di' pausa.",
    "no_favorites_add": "Su questo impianto non posso salvare i preferiti.",
    "volume_fixed":
        "Il volume di questo lettore è fisso: se non cambia niente, usa la manopola "
        "dell'amplificatore.",
    "mute_fixed":
        "Il volume di questo lettore è fisso, quindi il muto può non avere effetto. Per il "
        "silenzio di' pausa.",
    "muted": "Audio disattivato.",
    "unmuted": "Audio riattivato.",
    "shuffle_on": "Riproduzione casuale attivata.",
    "shuffle_off": "Riproduzione casuale disattivata.",
    "repeat_one": "Ripeto questa canzone.",
    "repeat_all": "Ripeto tutta la coda.",
    "repeat_off": "Ripetizione disattivata.",
    "restarted": "Riparto dall'inizio del brano.",
    "favorite_added": "Ho aggiunto {name} ai preferiti.",
    "favorite_exists": "{name} è già nei preferiti.",
    "favorite_unsavable": "Quello che sta suonando non si può salvare nei preferiti.",
    "favorite_only_current":
        "Nei preferiti posso salvare solo il brano che sta suonando.",
    "not_for_books":
        "Sta suonando un audiolibro: questo si può fare solo con la musica.",
    "help": "Puoi dirmi, per esempio: {listing}.",
    # What the help reads out: sentences, each of which the router acts on.
    "help_play": "metti, e il nome di un artista o di una canzone",
    "help_pause": "pausa",
    "help_next": "prossima canzone",
    "help_now": "che canzone è questa",
    "help_shuffle": "mischia le canzoni",
    "help_favorite": "aggiungi ai preferiti",
    "help_sleep": "spegni tra 30 minuti",
}
