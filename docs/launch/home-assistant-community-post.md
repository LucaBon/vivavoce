# Home Assistant community post — draft

> **DRAFT. Not posted.** Post to: community.home-assistant.io → Share your
> Projects. Title: **Vivavoce: ask Assist for a song, and hear what really started
> (LMS or Music Assistant, Italian and English)**
>
> **Before posting, all of these must be true:**
> 1. the next release is out, the app installs from the store at that version, and
>    "play Queen" fills the queue (0.9.0 does not do it);
> 2. Luca has followed the DEPLOY.md steps on a real Home Assistant, from adding
>    the repository to a sentence said to Assist;
> 3. the voice satellite question ("which one?" out loud) has been tried on a real
>    satellite, or the sentence saying it has not is still below;
> 4. the shop page opens and sells: the app shows a link to it;
> 5. the forum's current rules allow a project with a paid part.

---

Vivavoce is a small server that turns a sentence into the right song on an LMS
(Squeezebox, Daphile) or on Music Assistant. It runs as a Home Assistant app, and a
blueprint connects it to Assist.

**Ask for a song. The right one plays, or Vivavoce asks you.**

- "play Comfortably Numb by Pink Floyd" → "Playing Comfortably Numb by Pink Floyd."
- "play Queen" → the queue fills with Queen
- "play Another Brick in the Wall" → it reads the versions it found, and you answer
  "the 2"

The answer is what started, not what the microphone thought it heard. If it finds
nothing, it says so. If Vivavoce cannot be reached, it says that too, instead of
"Done".

**What it takes over, and what it doesn't.** The blueprint listens for requests for
music, the queue, "what's playing" and a music sleep timer, in **Italian and
English**. Pause, skip and volume stay with Home Assistant, and so does everything
else. Removing it means deleting one automation. No LLM is involved.

**What you need**

- An LMS/Daphile or a Music Assistant server. Vivavoce does not play music itself.
- Home Assistant OS or Supervised for the app, on 64-bit hardware. On other installs,
  run the Docker image and point the blueprint at it.
- One `rest_command` in `configuration.yaml`: a blueprint cannot add it for you.

**What to know first**

- It is **not** a HACS integration and adds no entities. It is an app plus a
  blueprint.
- Asking "which one?" and waiting for the answer works only on a voice satellite.
  **I have not tried that part on real hardware.** On the phone and the dashboard it
  reads the list, and you answer with a new sentence.
- Music Assistant support has been tested against a simulated server only. LMS has
  been tested on a real one.
- The app also gives you a web page with tap to talk. There the browser does the
  speech recognition (Chrome sends audio to Google, Safari to Apple). Through Assist,
  it is the speech-to-text you already chose.

The core is open source (AGPL) and free, Assist included. Playing in the room you
speak from is part of a one-time Pro license, with a wake word for the web page and a
PIN-protected blocklist. Local Whisper is not available in the app. Every install
starts with 14 days of full Pro, with no key and no card.

Repository and setup: **https://github.com/LucaBon/vivavoce**

If you have a voice satellite, I would like to know what happens when it asks "which
one?".
