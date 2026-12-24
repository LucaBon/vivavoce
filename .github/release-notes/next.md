<!-- DRAFT: this version is not released. At the release, rename this file to
X.Y.Z.md, write the version and the month in the last two lines, check the text
against the changelog, and delete this comment. RELEASING.md, step 2. -->

Say an artist's name and hear that artist. Tap the microphone and talk, for
free.

### New

- **Tap-to-talk is free.** Tap the microphone and speak, with your browser's
  speech recognition, also after the Pro trial ends. The wake word, more than
  one room, kid-safe, local speech recognition and the choice of reading voice
  stay in Pro. A line under the microphone says where your voice goes.
- **«metti i Queen» fills the queue with Queen.** So do "play Queen", «mets les
  Beatles», «spiel Die Ärzte» and «pon a Rosalía». You can also add an artist
  to the queue, or play them next.
- **The everyday commands that were missing**, in Italian, English, Spanish,
  French and German: shuffle, repeat, mute and unmute, start again, add this
  song to favourites. Ask «cosa sai fare» to hear what works on your hi-fi.
- **More ways to say the same thing**: «metti qualcosa dei Pink Floyd», "play
  some Oasis", «un disco dei Queen», «abbassa un po'», «è troppo forte», «volume a
  metà», «chi canta?».

### Changed

- **A name on its own now means the artist.** «metti Black Sabbath» plays the
  band. For the song, say «metti la canzone Black Sabbath».
- **Turning the sound off mutes it** instead of pausing, in French, German and
  Spanish: «coupe le son», «mach den Ton aus», «quita el sonido». To pause,
  name the music: «coupe la musique».
- **Honest replies when the volume is locked.** On a player with a fixed output
  level, common on Daphile, Vivavoce no longer says it turned the volume down:
  it tells you to use the knob if nothing changes. The slider on the page is
  off and says why.

### Fixed

- If you name the artist, someone else's song no longer starts. When there is
  no close match, Vivavoce offers what it found or says it is not there.
- Streaming services are found even when Vivavoce starts before the music
  server is ready, for example after a power cut.
- An audiobook plays its chapters in order, even if shuffle or the repeat of
  one song was left on.
- In German, «mach die Musik in 30 Minuten aus» sets a timer. It used to stop
  the music at once.
- With local recognition installed, the speech model uses memory only while
  Pro or the trial is active.

### Good to know when you update

- **Home Assistant:** import the blueprint again to get the new sentence it
  recognises.

Docker image, for amd64 and arm64: `ghcr.io/lucabon/vivavoce:X.Y.Z`

[Full changelog, in Italian](https://github.com/LucaBon/vivavoce/blob/vX.Y.Z/CHANGELOG.md#xyz--month-year)
