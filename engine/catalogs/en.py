"""English message catalog — see ``it.py`` for the reference wording and
``__init__.py`` for the contract.
"""

from __future__ import annotations

CODE = "en"
MESSAGES = {
    # -- shared errors / gates ---------------------------------------------
    "err_unreachable":
        "I can't reach the system right now. Please try again in a moment.",
    "err_unreachable_service":
        "I can't reach {service} right now. Please try again in a moment.",
    "err_busy":
        "I'm still answering the phrase before this one. Please try again in "
        "a moment.",
    # -- what this system cannot do ----------------------------------------
    # Declared by the backend and asked before anything is offered (see
    # player/protocols.py). A sentence somebody can act on, instead of the
    # AttributeError three frames down that used to come out as «non riesco
    # a contattare l'impianto» — a lie about a hi-fi that is answering.
    "no_search":
        "This system can't search for music: I can control what's playing, "
        "though.",
    "no_local_library": "This system has no local library.",
    "no_favorites": "This system doesn't keep favourites.",
    "no_moods": "This system can't browse by genre or by year.",
    "no_sleep_timer": "This system has no sleep timer.",
    "no_rooms": "This system has only one player, so I can't pick a room.",

    "blocked":
        "That song exists, but it's on the blocked-songs list, so I can't "
        "play it.",
    "not_owner": "Only the parent can change the blocked-songs list.",
    "service_offline":
        "{service} isn't connected. Open the {system} settings and sign in "
        "again.",
    "no_service_online":
        "No streaming service is connected. Open the {system} settings and "
        "sign in again.",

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
        "What I have of {query} in your music comes from {service}, which "
        "isn't connected.",
    "service_not_connected": "{service} isn't connected.",
    "player_not_connected": "The player isn't answering: it's switched off or disconnected.",
    "offer_play_from": "Shall I play it from {service}?",
    # The two buttons the web app puts under an offer, and the words it
    # sends when one is tapped: they have to be answers the language pack's
    # ``yes``/``no`` patterns actually parse, because tapping is typing.
    "offer_yes": "Yes",
    "offer_no": "No",
    "offer_declined": "All right.",

    # -- labels / list read-outs -------------------------------------------
    "generic_track": "track",
    "label_title_artist": "{title} by {artist}",
    "enum_item": "{n}: {name}",
    "didyoumean": "I found several for {query}. {listing}. Which one should I play?",

    # -- play (streaming) ----------------------------------------------------
    "ask_title": "I didn't catch the title. Can you repeat?",
    "no_track_found": "I couldn't find any track for {title}.",
    "no_track_by": "I couldn't find {title} by {artist}.",
    "no_track_by_offer":
        "I couldn't find {query} by {artist}. I do have: {listing}. "
        "Which one should I play?",
    "playing": "Playing {name}.",
    "playing_by": "Playing {name} by {artist}.",
    "album_not_found": "I couldn't find the album {album}.",
    "playing_track_from_album": "Playing {title} from the album {album}.",
    "track_not_in_album":
        "I couldn't find {title} in the album {album}; playing the album.",
    "playing_album": "Playing the album {album}.",
    "ask_album": "I didn't catch which album. Can you repeat?",
    "ask_artist": "I didn't catch the artist. Can you repeat?",
    "artist_not_found": "I couldn't find the artist {artist}.",
    "artist_unplayable": "I can't play the artist {artist}.",
    "playing_artist": "Playing music by {artist}.",
    "ask_playlist": "I didn't catch which playlist. Can you repeat?",
    "playlist_not_found": "I couldn't find the playlist {name}.",
    "playing_playlist": "Playing the playlist {name}.",

    # -- queue (add to end / play next) --------------------------------------
    "queued": "Added {name} to the queue.",
    "queued_by": "Added {name} by {artist} to the queue.",
    "queued_next": "I'll play {name} right after this one.",
    "queued_next_by": "I'll play {name} by {artist} right after this one.",
    "queued_artist": "Added music by {artist} to the queue.",
    "queued_next_artist": "I'll play music by {artist} right after this one.",
    "playing_track_from_album_queued":
        "Added {title} from the album {album} to the queue.",
    "playing_track_from_album_queued_next":
        "I'll play {title} from the album {album} right after this one.",
    "track_not_in_album_queued":
        "I couldn't find {title} in the album {album}; added the album to the queue.",
    "track_not_in_album_queued_next":
        "I couldn't find {title} in the album {album}; I'll play the album right after this one.",
    "playing_album_queued": "Added the album {album} to the queue.",
    "playing_album_queued_next": "I'll play the album {album} right after this one.",
    "playing_local_album_queued":
        "Added the album {title} from your music to the queue.",
    "playing_local_album_queued_next":
        "I'll play the album {title} from your music right after this one.",
    "playing_local_queued": "Added {title} from your music to the queue.",
    "playing_local_queued_next":
        "I'll play {title} from your music right after this one.",
    "queue_cleared": "Queue cleared.",
    "queue_empty": "The queue is empty.",
    "queue_list": "Coming up: {listing}.",

    # -- favorites & radio ----------------------------------------------------
    "favorites_empty": "You don't have any saved favorites.",
    "playing_favorites": "Playing your favorites.",
    "ask_radio": "Which radio station?",
    "radio_not_found":
        "I couldn't find a radio station called {name} among your favorites.",
    "playing_radio": "Playing the radio station {name}.",

    # -- moods (vague requests — see engine/moods.py) -------------------------
    "playing_mood_genre":
        "I've put on some {genre}{tag}. Say another one if it doesn't fit.",
    "playing_mood_playlist":
        "I've put on the {name} playlist{tag}. Say another one if it doesn't fit.",
    "playing_mood_year":
        "I've put on something from {year}{tag}. Say another one if it doesn't fit.",
    "mood_not_found": "I couldn't find anything that fits in your music.",
    "mood_exhausted": "I'm out of ideas. Try naming a genre.",

    # -- transport / info ----------------------------------------------------
    "paused": "Paused.",
    "resumed": "Resuming playback.",
    "next_track": "Next track.",
    "previous_track": "Previous track.",
    "volume_up": "Volume up.",
    "volume_down": "Volume down.",
    "volume_set": "Volume at {level}.",
    "volume_range": "The volume goes from 0 to 100.",
    "ask_sleep": "I didn't catch in how many minutes to stop. Can you repeat?",
    "sleep_set": "Okay, stopping in {minutes} minutes.",
    "sleep_set_one": "Okay, stopping in one minute.",
    "sleep_set_seconds": "Okay, stopping in {seconds} seconds.",
    "sleep_too_long": "That's too far off: I can stop in at most {max} minutes.",
    "sleep_cancelled": "Sleep timer cancelled.",
    "nothing_playing": "Nothing is playing right now.",
    # Spoken media (T5.4/T5.6): the relative seek and the audiobooks.
    "seek_forward": "Forward {span}.",
    "seek_back": "Back {span}.",
    "span_seconds": "{n} seconds",
    "span_minutes": "{n} minutes",
    "span_one_minute": "one minute",
    "ask_seek": "I didn't catch how far to skip. Can you repeat?",
    "no_seek": "This system cannot skip within a track.",
    "no_speed": "Reading speed is changed from the app: I can't do that here yet.",
    "book_playing": "Playing the audiobook {title}.",
    "book_playing_by": "Playing the audiobook {title} by {author}.",
    "book_did_you_mean": "Do you mean the audiobook {title}?",
    "book_did_you_mean_by": "Do you mean the audiobook {title} by {author}?",
    "no_book_found": "I found no audiobook for {title}.",
    "book_no_audio": "{title} has nothing to listen to: it may be an e-book only.",
    "book_resumed": "Resuming \"{title}\" {position} in.",
    "book_from_start":
        "I can't resume \"{title}\" at {position} in: this system plays it from the start.",
    # How far in a resumed book starts, as the phrase above says it.
    "resume_one_minute": "one minute",
    "resume_minutes": "{n} minutes",
    "resume_one_hour": "one hour",
    "resume_hours": "{n} hours",
    "resume_hours_minutes": "{hours} and {minutes}",
    # Chapters (T5.6): where the book is, and moving through it.
    "chapter_now": "You are on chapter {n} of {total}.",
    "chapter_now_titled": "You are on chapter {n} of {total}, \"{title}\".",
    "chapter_playing": "Chapter {n} of {total}.",
    "chapter_playing_titled": "Chapter {n} of {total}, \"{title}\".",
    "chapter_first": "This is already the first chapter.",
    "chapter_last": "This is already the last chapter.",
    "chapter_file_start": "I couldn't reach chapter {n}: playing from the start of the file.",
    "no_seek_chapter": "This system cannot jump to a chapter that starts partway through a file.",
    "chapter_unplaceable": "I can't tell where that chapter starts in the book's files.",
    "no_book_playing": "No audiobook I started is playing right now.",
    "now_playing": "Now playing {title}.",
    "now_playing_by": "Now playing {title} by {artist}.",
    "paused_on": "Paused on {title}.",
    "paused_on_by": "Paused on {title} by {artist}.",

    # -- lists -> numbered choice -------------------------------------------
    "which_artist": "Which artist?",
    "no_tracks_for": "I couldn't find tracks for {artist}.",
    "top_tracks":
        "Here are the most played tracks by {artist}. {listing}. "
        "Which one should I play?",
    "no_open_list":
        "First ask me for a list, for example: which are the top tracks by Pink Floyd.",
    "pick_range": "Pick a number from 1 to {n}.",

    # -- local library --------------------------------------------------------
    "ask_query": "I didn't catch what to play. Can you repeat?",
    "local_not_found": "I couldn't find {query} in your music.",
    "playing_local_album": "Playing the album {title} from your music.",
    "playing_local": "Playing {title} from your music.",
    "local_no_artist": "I don't have {artist} in your music.",
    "local_no_albums": "I couldn't find albums by {artist}.",
    "local_albums": "By {artist} I have: {listing}. Which one should I play?",

    # -- kid-safe blocklist ---------------------------------------------------
    "ask_block": "I didn't catch what to block. Can you repeat?",
    "already_blocked": "{term} is already in the blocked-songs list.",
    "blocklist_save_error":
        "I can't save the list right now. Please try again in a moment.",
    "settings_save_error":
        "I can't save the settings right now. Please try again in a moment.",
    "block_added": "Ok, I blocked {term}.",
    "ask_unblock": "I didn't catch what to unblock. Can you repeat?",
    "not_in_blocklist": "{term} is not in the blocked-songs list.",
    "blocklist_update_error":
        "I can't update the list right now. Please try again in a moment.",
    "block_removed": "Ok, I unblocked {term}.",
    "blocklist_empty": "The blocked-songs list is empty.",
    "blocklist_listing": "Blocked songs: {terms}.",

    # -- web router (localvoice) ---------------------------------------------
    # Source tag appended to a play confirmation: with three sources (local,
    # TIDAL, Qobuz) the reply must say which one answered.
    "from_service": " from {service}",
    "from_local": " from your music",
    # Room tag appended when a command targets another player ("… in the
    # kitchen"): {room} is the player's LMS name, spoken as-is.
    "in_room": " in {room}",
    # See the Italian catalog for why an overruled room still gets said.
    "read_as_title": " — I read that as a title, so it's playing here",
    # See the Italian catalog for why this names the room and offers the way
    # out instead of reusing the shared ``pro_required``.
    "room_needs_pro":
        "Doing that in {room} needs Pro. "
        "Say it without the room and I'll do it here.",
    # See the Italian catalog for why an unresolved room refuses instead of
    # falling back to the default player.
    # {rooms}: the players a spoken room could be, by their full names.
    "room_ambiguous":
        "Which one: {rooms}? "
        "Say it again with the full name of the room.",
    "room_unknown":
        "I haven't got a player called {room}, or it isn't connected. "
        "Check the player names.",
    "heard_nothing": "I didn't hear anything.",
    "router_fallback":
        "I didn't understand. Try: play, play the album, from my music, "
        "or which albums do I have by.",
    "internal_error": "Internal error: {error}",
    "pro_required":
        "This is a Pro feature: activate it from the page settings.",

    # -- everyday commands and the fixed volume (engine/everyday.py) ---------
    "err_refused": "The music system said no: that can't be done right now.",
    "no_shuffle": "This music system has no shuffle.",
    "no_repeat": "This music system can't repeat tracks.",
    "no_mute": "This music system has no mute. For silence, say pause.",
    "no_favorites_add": "I can't save favourites on this music system.",
    "volume_fixed":
        "This player's volume is fixed: if nothing changes, use the knob on the amplifier.",
    "mute_fixed":
        "This player's volume is fixed, so mute may do nothing. For silence, say pause.",
    "muted": "Sound off.",
    "unmuted": "Sound back on.",
    "shuffle_on": "Shuffle on.",
    "shuffle_off": "Shuffle off.",
    "repeat_one": "Repeating this song.",
    "repeat_all": "Repeating the whole queue.",
    "repeat_off": "Repeat off.",
    "restarted": "Starting the track over.",
    "favorite_added": "Added {name} to your favourites.",
    "favorite_exists": "{name} is already in your favourites.",
    "favorite_unsavable": "What is playing can't be saved to your favourites.",
    "favorite_only_current": "I can only add the track playing now to your favourites.",
    "not_for_books": "An audiobook is playing: that only works with music.",
    "help": "You can say, for example: {listing}.",
    # What the help reads out: sentences, each of which the router acts on.
    "help_play": "play, and the name of an artist or a song",
    "help_pause": "pause",
    "help_next": "next song",
    "help_now": "what song is this",
    "help_shuffle": "shuffle the songs",
    "help_favorite": "add this to my favourites",
    "help_sleep": "stop in 30 minutes",
}
