"""French message catalog — see ``it.py`` for the reference wording and
``__init__.py`` for the contract.
"""

from __future__ import annotations

CODE = "fr"
MESSAGES = {
    # -- shared errors / gates ---------------------------------------------
    "err_unreachable":
        "Je n'arrive pas à joindre le système pour le moment. "
        "Réessaie dans un instant.",
    "err_unreachable_service":
        "Je n'arrive pas à joindre {service} pour le moment. "
        "Réessaie dans un instant.",
    "err_busy":
        "Je réponds encore à la phrase précédente. "
        "Réessaie dans un instant.",
    # -- what this system cannot do ----------------------------------------
    # Declared by the backend and asked before anything is offered (see
    # player/protocols.py). A sentence somebody can act on, instead of the
    # AttributeError three frames down that used to come out as «non riesco
    # a contattare l'impianto» — a lie about a hi-fi that is answering.
    "no_search":
        "Ce système ne sait pas chercher de musique : je peux commander ce "
        "qui joue.",
    "no_local_library": "Ce système n'a pas de bibliothèque locale.",
    "no_favorites": "Ce système ne garde pas de favoris.",
    "no_moods": "Ce système ne sait pas parcourir par genre ou par année.",
    "no_sleep_timer": "Ce système n'a pas de minuteur d'arrêt.",
    "no_rooms":
        "Ce système n'a qu'un seul lecteur, je ne peux donc pas choisir la "
        "pièce.",

    "blocked":
        "Ce morceau existe, mais il est dans la liste des morceaux bloqués, "
        "donc je ne peux pas le jouer.",
    "not_owner":
        "Seul un parent peut modifier la liste des morceaux bloqués.",
    "service_offline":
        "{service} n'est pas connect\u00e9. Ouvre les r\u00e9glages de {system} "
        "et reconnecte-toi.",
    "no_service_online":
        "Aucun service de streaming n'est connect\u00e9. Ouvre les r\u00e9glages "
        "de {system} et reconnecte-toi.",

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
        "Ce que j'ai de {query} dans ta musique vient de {service}, qui n'est "
        "pas connect\u00e9.",
    "service_not_connected": "{service} n'est pas connect\u00e9.",
    "player_not_connected":
        "Le lecteur ne r\u00e9pond pas : il est \u00e9teint ou "
        "d\u00e9connect\u00e9.",
    "offer_play_from": "Tu veux que je le mette depuis {service} ?",
    # The two buttons the web app puts under an offer, and the words it
    # sends when one is tapped: they have to be answers the language pack's
    # ``yes``/``no`` patterns actually parse, because tapping is typing.
    "offer_yes": "Oui",
    "offer_no": "Non",
    "offer_declined": "D'accord.",

    # -- labels / list read-outs -------------------------------------------
    "generic_track": "morceau",
    "label_title_artist": "{title} de {artist}",
    "enum_item": "{n} : {name}",
    "didyoumean":
        "J'en ai trouvé plusieurs pour {query}. {listing}. Lequel je mets ?",

    # -- play (streaming) ----------------------------------------------------
    "ask_title": "Je n'ai pas saisi le titre. Tu peux répéter ?",
    "no_track_found": "Je n'ai trouvé aucun morceau pour {title}.",
    "no_track_by": "Je n'ai pas trouvé {title} de {artist}.",
    "no_track_by_offer":
        "Je n'ai pas {query} de {artist}. J'ai ceux-ci : {listing}. "
        "Lequel je mets ?",
    "playing": "Je mets {name}.",
    "playing_by": "Je mets {name} de {artist}.",
    "album_not_found": "Je n'ai pas trouvé l'album {album}.",
    "playing_track_from_album": "Je mets {title} de l'album {album}.",
    "track_not_in_album":
        "Je n'ai pas trouvé {title} dans l'album {album} ; je mets l'album.",
    "playing_album": "Je mets l'album {album}.",
    "ask_album": "Je n'ai pas saisi quel album. Tu peux répéter ?",
    "ask_artist": "Je n'ai pas saisi l'artiste. Tu peux répéter ?",
    "artist_not_found": "Je n'ai pas trouvé l'artiste {artist}.",
    "artist_unplayable": "Je ne peux pas jouer l'artiste {artist}.",
    "playing_artist": "Je mets la musique de {artist}.",
    "ask_playlist": "Je n'ai pas saisi quelle playlist. Tu peux répéter ?",
    "playlist_not_found": "Je n'ai pas trouvé la playlist {name}.",
    "playing_playlist": "Je mets la playlist {name}.",

    # -- queue (add to end / play next) --------------------------------------
    "queued": "J'ai ajouté {name} à la file d'attente.",
    "queued_by": "J'ai ajouté {name} de {artist} à la file d'attente.",
    "queued_next": "Je mets {name} juste après celle-là.",
    "queued_next_by": "Je mets {name} de {artist} juste après celle-là.",
    "queued_artist": "J'ai ajouté la musique de {artist} à la file d'attente.",
    "queued_next_artist": "Je mets la musique de {artist} juste après celle-là.",
    "playing_track_from_album_queued":
        "J'ai ajouté {title} de l'album {album} à la file d'attente.",
    "playing_track_from_album_queued_next":
        "Je mets {title} de l'album {album} juste après celle-là.",
    "track_not_in_album_queued":
        "Je n'ai pas trouvé {title} dans l'album {album} ; "
        "j'ai ajouté l'album à la file d'attente.",
    "track_not_in_album_queued_next":
        "Je n'ai pas trouvé {title} dans l'album {album} ; "
        "je mets l'album juste après celle-là.",
    "playing_album_queued": "J'ai ajouté l'album {album} à la file d'attente.",
    "playing_album_queued_next": "Je mets l'album {album} juste après celle-là.",
    "playing_local_album_queued":
        "J'ai ajouté l'album {title} de ta musique à la file d'attente.",
    "playing_local_album_queued_next":
        "Je mets l'album {title} de ta musique juste après celle-là.",
    "playing_local_queued":
        "J'ai ajouté {title} de ta musique à la file d'attente.",
    "playing_local_queued_next":
        "Je mets {title} de ta musique juste après celle-là.",
    "queue_cleared": "File d'attente vidée.",
    "queue_empty": "La file d'attente est vide.",
    "queue_list": "À suivre : {listing}.",

    # -- favorites & radio ----------------------------------------------------
    "favorites_empty": "Tu n'as aucun favori enregistré.",
    "playing_favorites": "Je mets tes favoris.",
    "ask_radio": "Quelle station de radio ?",
    "radio_not_found":
        "Je n'ai pas trouvé de station de radio appelée {name} dans tes favoris.",
    "playing_radio": "Je mets la station {name}.",

    # -- moods (vague requests — see engine/moods.py) -------------------------
    "playing_mood_genre":
        "J'ai mis du {genre}{tag}. Dis-m'en une autre si ça ne va pas.",
    "playing_mood_playlist":
        "J'ai mis la playlist {name}{tag}. Dis-m'en une autre si ça ne va pas.",
    "playing_mood_year":
        "J'ai mis quelque chose de {year}{tag}. Dis-m'en une autre si ça ne va pas.",
    "mood_not_found": "Je n'ai rien trouvé qui convienne dans ta musique.",
    "mood_exhausted": "Je suis à court d'idées. Essaie de nommer un genre.",

    # -- transport / info ----------------------------------------------------
    "paused": "En pause.",
    "resumed": "Je reprends la lecture.",
    "next_track": "Morceau suivant.",
    "previous_track": "Morceau précédent.",
    "volume_up": "Je monte le son.",
    "volume_down": "Je baisse le son.",
    "volume_set": "Volume à {level}.",
    "volume_range": "Le volume va de 0 à 100.",
    "ask_sleep":
        "Je n'ai pas saisi dans combien de minutes arrêter. Tu peux répéter ?",
    "sleep_set": "D'accord, j'arrête dans {minutes} minutes.",
    "sleep_set_one": "D'accord, j'arrête dans une minute.",
    "sleep_set_seconds": "D'accord, j'arrête dans {seconds} secondes.",
    "sleep_too_long":
        "C'est trop loin : je peux arrêter dans {max} minutes au maximum.",
    "sleep_cancelled": "Minuterie annulée.",
    "nothing_playing": "Rien ne joue en ce moment.",
    # Spoken media (T5.4/T5.6): the relative seek and the audiobooks.
    "seek_forward": "J'avance de {span}.",
    "seek_back": "Je recule de {span}.",
    "span_seconds": "{n} secondes",
    "span_minutes": "{n} minutes",
    "span_one_minute": "une minute",
    "ask_seek": "Je n'ai pas compris de combien me d\u00e9placer. Tu peux r\u00e9p\u00e9ter ?",
    "no_seek": "Ce syst\u00e8me ne sait pas se d\u00e9placer dans un morceau.",
    "no_speed": "La vitesse de lecture se change depuis l'application : je ne "
                "peux pas encore le faire ici.",
    "book_playing": "Je mets le livre audio {title}.",
    "book_playing_by": "Je mets le livre audio {title} de {author}.",
    "book_did_you_mean": "Tu veux dire le livre audio {title} ?",
    "book_did_you_mean_by": "Tu veux dire le livre audio {title} de {author} ?",
    "no_book_found": "Je n'ai trouv\u00e9 aucun livre audio pour {title}.",
    "book_no_audio": "{title} n'a rien \u00e0 \u00e9couter : c'est peut-\u00eatre un e-book.",
    "book_resumed": "Je reprends \"{title}\" \u00e0 {position} du d\u00e9but.",
    "book_from_start":
        "Je ne peux pas reprendre \"{title}\" à {position} du début : "
        "ce système le relance depuis le début.",
    # How far in a resumed book starts, as the phrase above says it.
    "resume_one_minute": "une minute",
    "resume_minutes": "{n} minutes",
    "resume_one_hour": "une heure",
    "resume_hours": "{n} heures",
    "resume_hours_minutes": "{hours} et {minutes}",
    # Chapters (T5.6): where the book is, and moving through it.
    "chapter_now": "Tu es au chapitre {n} sur {total}.",
    "chapter_now_titled": "Tu es au chapitre {n} sur {total}, \"{title}\".",
    "chapter_playing": "Chapitre {n} sur {total}.",
    "chapter_playing_titled": "Chapitre {n} sur {total}, \"{title}\".",
    "chapter_first": "C'est déjà le premier chapitre.",
    "chapter_last": "C'est déjà le dernier chapitre.",
    "chapter_file_start":
        "Je n'ai pas pu atteindre le chapitre {n} : je reprends au début du fichier.",
    "no_seek_chapter":
        "Ce système ne sait pas sauter à un chapitre qui commence au milieu d'un fichier.",
    "chapter_unplaceable": "Je ne sais pas où ce chapitre commence dans les fichiers du livre.",
    "no_book_playing": "Aucun livre audio lancé par moi n'est en cours de lecture.",
    "now_playing": "En ce moment : {title}.",
    "now_playing_by": "En ce moment : {title} de {artist}.",
    "paused_on": "En pause sur {title}.",
    "paused_on_by": "En pause sur {title} de {artist}.",

    # -- lists -> numbered choice -------------------------------------------
    "which_artist": "Quel artiste ?",
    "no_tracks_for": "Je n'ai pas trouvé de morceaux de {artist}.",
    "top_tracks":
        "Voici les morceaux les plus écoutés de {artist}. {listing}. "
        "Lequel je mets ?",
    "no_open_list":
        "Demande-moi d'abord une liste, par exemple : quels sont les "
        "meilleurs morceaux de Pink Floyd.",
    "pick_range": "Choisis un numéro entre 1 et {n}.",

    # -- local library --------------------------------------------------------
    "ask_query": "Je n'ai pas saisi quoi mettre. Tu peux répéter ?",
    "local_not_found": "Je n'ai pas trouvé {query} dans ta musique.",
    "playing_local_album": "Je mets l'album {title} de ta musique.",
    "playing_local": "Je mets {title} de ta musique.",
    "local_no_artist": "Je n'ai pas {artist} dans ta musique.",
    "local_no_albums": "Je n'ai pas trouvé d'albums de {artist}.",
    "local_albums": "De {artist} j'ai : {listing}. Lequel je mets ?",

    # -- kid-safe blocklist ---------------------------------------------------
    "ask_block": "Je n'ai pas saisi quoi bloquer. Tu peux répéter ?",
    "already_blocked": "{term} est déjà dans la liste des morceaux bloqués.",
    "blocklist_save_error":
        "Je n'arrive pas à enregistrer la liste pour le moment. "
        "Réessaie dans un instant.",
    "settings_save_error":
        "Je n'arrive pas à enregistrer les réglages pour le moment. "
        "Réessaie dans un instant.",
    "block_added": "Ok, j'ai bloqué {term}.",
    "ask_unblock": "Je n'ai pas saisi quoi débloquer. Tu peux répéter ?",
    "not_in_blocklist": "{term} n'est pas dans la liste des morceaux bloqués.",
    "blocklist_update_error":
        "Je n'arrive pas à mettre à jour la liste pour le moment. "
        "Réessaie dans un instant.",
    "block_removed": "Ok, j'ai débloqué {term}.",
    "blocklist_empty": "La liste des morceaux bloqués est vide.",
    "blocklist_listing": "Morceaux bloqués : {terms}.",

    # -- web router (localvoice) ---------------------------------------------
    # Source tag appended to a play confirmation: with three sources (local,
    # TIDAL, Qobuz) the reply must say which one answered.
    "from_service": " sur {service}",
    "from_local": " de ta musique",
    # Room tag appended when a command targets another player ("… dans la
    # cuisine"): {room} is the player's LMS name, spoken as-is.
    "in_room": " dans {room}",
    # See the Italian catalog for why an overruled room still gets said.
    "read_as_title": " — je l'ai lu comme un titre, donc ça joue ici",
    # See the Italian catalog for why this names the room and offers the way
    # out instead of reusing the shared ``pro_required``.
    "room_needs_pro":
        "Faire ça dans {room} demande la version Pro. "
        "Dis-le sans la pièce et je le fais ici.",
    # See the Italian catalog for why an unresolved room refuses instead of
    # falling back to the default player.
    # {rooms}: the players a spoken room could be, by their full names.
    "room_ambiguous":
        "Laquelle : {rooms} ? "
        "Répète la commande avec le nom complet de la pièce.",
    "room_unknown":
        "Je n'ai aucun lecteur qui s'appelle {room}, ou il n'est pas "
        "connecté. Vérifie les noms des lecteurs.",
    "heard_nothing": "Je n'ai rien entendu.",
    "router_fallback":
        "Je n'ai pas compris. Essaie : mets, mets l'album, de ma musique, "
        "ou quels albums j'ai de.",
    "internal_error": "Erreur interne : {error}",
    "pro_required":
        "C'est une fonction Pro : active-la dans les réglages de la page.",

    # -- everyday commands and the fixed volume (engine/everyday.py) ---------
    "err_refused": "Le système a refusé : ce n'est pas possible pour l'instant.",
    "no_shuffle": "Ce système n'a pas de lecture aléatoire.",
    "no_repeat": "Ce système ne sait pas répéter les morceaux.",
    "no_mute": "Ce système ne sait pas couper le son. Pour le silence, dis pause.",
    "no_favorites_add": "Je ne peux pas enregistrer de favoris sur ce système.",
    "volume_fixed":
        "Le volume de ce lecteur est fixe : si rien ne change, utilise le bouton de "
        "l'amplificateur.",
    "mute_fixed":
        "Le volume de ce lecteur est fixe, donc couper le son peut ne rien changer. Pour le "
        "silence, dis pause.",
    "muted": "Son coupé.",
    "unmuted": "Son rétabli.",
    "shuffle_on": "Lecture aléatoire activée.",
    "shuffle_off": "Lecture aléatoire désactivée.",
    "repeat_one": "Je répète cette chanson.",
    "repeat_all": "Je répète toute la file.",
    "repeat_off": "Répétition désactivée.",
    "restarted": "Je reprends le morceau au début.",
    "favorite_added": "J'ai ajouté {name} aux favoris.",
    "favorite_exists": "{name} est déjà dans les favoris.",
    "favorite_unsavable":
        "Ce qui passe en ce moment ne peut pas être enregistré dans les favoris.",
    "favorite_only_current": "Je ne peux ajouter aux favoris que le morceau en cours.",
    "not_for_books": "C'est un livre audio : ça ne marche qu'avec la musique.",
    "help": "Tu peux dire, par exemple : {listing}.",
    # What the help reads out: sentences, each of which the router acts on.
    "help_play": "mets, et le nom d'un artiste ou d'une chanson",
    "help_pause": "pause",
    "help_next": "chanson suivante",
    "help_now": "c'est quoi cette chanson",
    "help_shuffle": "mélange les chansons",
    "help_favorite": "ajoute aux favoris",
    "help_sleep": "arrête dans 30 minutes",
}
