# Lyrion forum launch post — draft

> **DRAFT. Not posted.** Post to: forums.lyrion.org → 3rd party software. Title:
> **[ANNOUNCE] Vivavoce: ask for a song, the right one plays, or it asks you**
>
> **Before posting, all of these must be true:**
> 1. the next release is out, with its Docker image: free tap to talk, "play
>    Queen" filling the queue, and shuffle, repeat, mute, start over, add to favourites
>    and "what can I say" are not in 0.9.0;
> 2. the shop page opens and sells, `<<LEMON SQUEEZY LINK>>` below is replaced,
>    and `PRO_STORE_URL` in `localvoice/static/js/pro.js` is the same address;
> 3. the video from [video-shot-list.md](video-shot-list.md) is attached, with the
>    two screenshots in `docs/assets/`;
> 4. Luca has said each sentence below to a real LMS, and the first line about
>    their own household is true as written.

---

Hi all, long-time LMS household here. I wanted to **start** music by voice, not
just pause and skip, so I wrote a small web app that runs next to your LMS.

**Ask for a song. The right one plays, or Vivavoce asks you.**

```
docker run -d --name vivavoce --network host --restart unless-stopped \
  -v vivavoce-data:/data ghcr.io/lucabon/vivavoce:latest
```

It finds the LMS by itself. (Plain Python and a Home Assistant app work too.)
Open it on a phone on your network, tap the mic or type, and say:

- *"play Comfortably Numb by Pink Floyd"*: that song, from your library, TIDAL,
  Qobuz or Spotify, whichever plugins you have;
- *"play Queen"*: the queue fills with Queen;
- *"which albums do I have by Yes"*, then *"play number 2"*, or tap the button;
- *"add Money to the queue"*, *"shuffle"*, *"repeat this song"*, *"half volume"*,
  *"turn off in 30 minutes"*;
- *"what can I say"*, when you forget the rest.

When different songs match, it **asks** instead of picking for you. When you name
an artist, it does not play somebody else's version. The matching is rules and
scoring, with no LLM. Vivavoce sends only commands, so the audio goes from LMS to
your player exactly as before.

It speaks English, Italian, German, French and Spanish. For browsing it opens
**Material Skin inside the page**, your own installed copy, with the microphone
still on screen.

**The honest bits:**

- Ask for a title alone on a streaming service, and if several artists have a song
  with that exact name it plays the service's first one and says whose it is. Name
  the artist to choose. In your own library it asks.
- The mic uses the browser's speech engine: Chrome sends the audio to Google,
  Safari to Apple. Firefox has none and Edge often fails. The text box works
  everywhere. With Pro you can run **Whisper on your own server** instead, and the
  audio stays on your network; it is an optional install and needs a 64-bit OS.
- With the browser engine, the wake word beeps on Android at every listening
  restart. There is an optional **server-side wake word** (Vosk) that avoids it.
  You say the word, wait for the beep, then the command, and the phrase must be
  made of real words. It also installs on a 32-bit Pi. Neither engine is in the
  ready-made Docker image: DEPLOY.md shows how to build one with them.
- The mic needs HTTPS, so there is a certificate warning the first time. The page
  walks you through installing the local CA on your device.
- If your player's volume is fixed, as on many Daphile setups, it tells you so
  instead of pretending.
- Spanish, French and German have not been reviewed by native speakers yet.
- No telemetry and no accounts. "Report this phrase" saves on your device and
  opens a GitHub issue for you to read before sending.

**Price.** The core is free and **open source (AGPL)**: tap to talk, typing, all
search and playback, queue, now playing. A one-time **Pro license, 11,90 €, launch
price 8,90 €**, adds the wake word, rooms (*"play Time in the kitchen"*),
PIN-protected kid-safe, read-back voices and local speech recognition. One
household, up to 5 devices, no subscription, works offline forever.

**Every install starts with 14 days of full Pro**: no key, no card, no account.
When it ends nothing breaks, and tap to talk keeps working. If you buy and change
your mind, Lemon Squeezy refunds within **14 days, no questions asked**. I never
see your payment data. The license check is simple and unobfuscated on purpose:
the key is how you keep the project going.

- Repo and docs: **https://github.com/LucaBon/vivavoce**
- Pro license: **<<LEMON SQUEEZY LINK>>**

I would most like to hear about sentences it gets wrong. The matching always does
the same thing with the same words, so one phrase is usually enough to reproduce
and fix it.
