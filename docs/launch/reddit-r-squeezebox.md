# r/squeezebox launch post — draft

> **DRAFT. Not posted.** Title: **I built voice control for LMS: ask for a song,
> the right one plays, or it asks you (runs at home, free core, one-time Pro)**
> Format: text post with the video and two or three screenshots.
>
> **Before posting, all of these must be true:**
> 1. the next release is out, with its Docker image: free tap to talk, "play
>    Queen" filling the queue, shuffle and "what can I say" are not in 0.9.0;
> 2. the shop page opens and sells, `<<LEMON SQUEEZY LINK>>` is replaced, and
>    `PRO_STORE_URL` in `localvoice/static/js/pro.js` is the same address;
> 3. the video from [video-shot-list.md](video-shot-list.md) and the two
>    screenshots in `docs/assets/` are attached;
> 4. Luca has said each sentence below to a real LMS;
> 5. the subreddit's current rules allow posting your own paid project.

---

I wanted to start music on my Squeezebox system by voice, not only pause it, and
to get the song I asked for. So I built a web app that runs next to LMS:

```
docker run -d --name vivavoce --network host --restart unless-stopped \
  -v vivavoce-data:/data ghcr.io/lucabon/vivavoce:latest
```

Any phone on your Wi-Fi opens it. Tap the mic or type:

- "play Comfortably Numb by Pink Floyd": that song, from your library, TIDAL,
  Qobuz or Spotify
- "play Queen": the queue fills with Queen
- "which albums do I have by Yes": a list, then "play number 2" or tap
- "add Money to the queue", "shuffle", "half volume", "turn off in 30 minutes"
- "what can I say": a few sentences that work on your system

If different songs match, it asks. If you name an artist, it does not play somebody
else's version. No LLM, just rules. It only sends commands, so your audio chain is
untouched. English, Italian, German, French and Spanish. Browsing stays with your
own Material Skin, opened inside the page.

**What to know first**

- A title alone, on a streaming service: if several artists have that exact title,
  it plays the service's first and says whose it is.
- The mic uses the browser's speech engine (Chrome sends audio to Google, Safari to
  Apple). Firefox has none, Edge often fails, the text box works everywhere.
- Pro can move speech recognition to Whisper on your own server. That is an
  optional install, needs a 64-bit OS and is not in the ready-made Docker image.
- The mic needs HTTPS, so expect a certificate warning the first time. The page
  walks you through it.
- No telemetry, no account.

**Price:** the core is free and open source (AGPL), tap to talk included. Wake word,
rooms, PIN-protected kid-safe, read-back voices and local speech recognition are a
one-time **Pro license, 11.90 € (8.90 € at launch)** per household, 5 devices,
offline forever, no subscription. Every install gets **14 days of full Pro** with no
key and no card. After that nothing breaks. Lemon Squeezy refunds within 14 days,
no questions asked.

Repo: **https://github.com/LucaBon/vivavoce** · Pro: **<<LEMON SQUEEZY LINK>>**

Tell me the sentences it gets wrong: one phrase is usually enough to fix it.
