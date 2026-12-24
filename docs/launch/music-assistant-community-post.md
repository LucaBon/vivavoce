# Music Assistant community post — draft

> **DRAFT. Not posted.** Post to: the Music Assistant community, in the space its
> rules give to third-party projects. Title: **Vivavoce, voice control for Music
> Assistant: looking for people to try it**
>
> **Before posting, all of these must be true:**
> 1. the next release is out: free tap to talk, "play Queen", shuffle, repeat, mute
>    and "add this to my favourites" are not in 0.9.0;
> 2. Luca has said each sentence below to a **real** Music Assistant server, and the
>    server version is written in the post. If this is still not done, the paragraph
>    "Where it stands" must stay as it is;
> 3. the shop page opens and sells: the app shows a link to it;
> 4. the community's current rules allow a project with a paid part.

---

Vivavoce is a web page on your network: tap the mic or type, and it plays what you
asked for on your Music Assistant players.

**Ask for a song. The right one plays, or Vivavoce asks you.**

- "play Comfortably Numb by Pink Floyd": that song, by them
- "play Queen": the queue fills with Queen
- "play Another Brick in the Wall": it lists the versions and waits for "play
  number 2", or a tap
- "add Money to the queue", "shuffle", "repeat this song", "mute", "half volume",
  "add this to my favourites", "turn off in 30 minutes"
- "what can I say"

English, Italian, German, French and Spanish. The matching is rules and scoring, with
no LLM.

**Setup.** Make a token in Music Assistant under Settings → Profile, then:

```
docker run -d --name vivavoce --network host --restart unless-stopped \
  -e VIVAVOCE_BACKEND=musicassistant \
  -e VIVAVOCE_BACKEND_URL=http://<music-assistant-ip>:8095 \
  -e VIVAVOCE_BACKEND_TOKEN=<token> \
  -v vivavoce-data:/data ghcr.io/lucabon/vivavoce:latest
```

There is also a Home Assistant app, and a blueprint to ask through Assist in Italian
and English.

**Where it stands.** Vivavoce started on Lyrion Music Server, where it runs on real
hardware. For Music Assistant, the commands were written from the server's source
code and **tested against a simulated server only**. I am looking for people willing
to try it on a real one and tell me what breaks.

**What is missing compared with LMS:** the server is not found by itself, so you give
the address; "music from the 80s" uses a streaming playlist instead of your library;
there is no browsing panel inside the page.

**What to know first:** tap to talk uses the browser's speech recognition (Chrome sends
the audio to Google, Safari to Apple; Firefox has none, Edge often fails). The text box
works in every browser. The page needs a one-time certificate step for the mic.

The core is free and open source (AGPL), tap to talk included. A one-time Pro license
adds a wake word, rooms, a PIN-protected blocklist, read-back voices and local speech
recognition. Every install starts with 14 days of full Pro, with no key and no card.

Repository: **https://github.com/LucaBon/vivavoce**
