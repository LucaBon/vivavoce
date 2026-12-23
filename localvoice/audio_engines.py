"""Which optional audio engines this box actually has, and which one wins.

Lifted out of ``server.py``, which the wake-word engine choice pushed past
the 400-line ceiling the repo sets itself (see ``tests/test_packaging.py``).
The seam is real rather than arithmetic: everything here answers one question
— *given what is installed on this machine, what can the app hear?* — and all
of it shares the same shape. Each engine is optional, each is probed rather
than imported at start-up, each degrades to a working default instead of an
error, and each has to say so out loud, because an engine that quietly is not
running is the most expensive kind of silence in this app.

The imports of ``pro.*`` live inside :func:`build`, not at module scope, for
the same reason they do in ``server.py``: those modules are cheap to import
but the packages behind them are not, and nothing here should cost anything
on a box that never switches these features on.

They are also *guarded*. ``licenses/README.md`` presents the AGPL core as
separable, and a bare import made that untrue: a checkout without ``pro/``
died at start-up with ``ModuleNotFoundError``, before the line that would
have explained what was missing. An absent Pro module is now the same answer
as an absent optional package — the engine is off, and the app says so out
loud, which is this module's whole rule.
"""

from __future__ import annotations

import os

import appdata


def build(args, data_dir: str, unavailable_note: str = "", when_pro=None):
    """Construct the optional engines and report them.

    Returns ``(transcriber, wakeword_sessions, wake_phrase_store)``. Any of
    the first two may be ``None`` or an unavailable engine — every caller
    downstream already treats that as a normal answer.

    ``when_pro`` is ``LicenseManager.when_pro``: it decides when the Whisper
    model is loaded. Without it nothing is loaded ahead of its first use.
    """
    # Riconoscimento vocale locale (Pro): il modello si carica qui solo con
    # Pro attivo, o appena lo diventa — sono 0,7-1 GB di RAM, e senza Pro
    # /transcribe risponde «pro_required» senza mai usarlo. I modelli
    # finiscono nella cartella dati (in Docker: il volume persistente), non
    # nell'immagine. Il default è RAM-aware: sotto
    # ~4 GB resta spento (tiny/base storpiano i titoli inglesi, small non ci
    # sta) a meno che --asr-model non lo forzi esplicitamente.
    try:
        from pro.asr import (WhisperTranscriber, default_model, total_ram_gib)
    except ImportError:
        WhisperTranscriber = None
    asr_model = args.asr_model or (default_model() if WhisperTranscriber else None)
    transcriber = None
    if WhisperTranscriber is None:
        print("Riconoscimento vocale locale non incluso in questa build: il "
              "microfono usa il riconoscimento del browser.")
    elif not WhisperTranscriber().available():
        print("Riconoscimento vocale locale non installato: il microfono usa "
              "il riconoscimento del browser. Per attivarlo: uv sync --group asr"
              + unavailable_note)
    elif asr_model:
        transcriber = WhisperTranscriber(
            asr_model, cache_dir=os.path.join(data_dir, "asr-models"))
        if when_pro is None or when_pro(transcriber.warm_up):
            print(f"Riconoscimento vocale locale attivo (faster-whisper, modello "
                  f"{asr_model}): l'audio del microfono resta in casa.")
        else:
            print(f"Riconoscimento vocale locale installato (faster-whisper, "
                  f"modello {asr_model}): fa parte di Pro, il modello si carica "
                  f"quando lo attivi, senza riavviare.")
    else:
        print(f"Riconoscimento vocale locale spento: questa macchina ha "
              f"~{total_ram_gib():.1f} GiB di RAM — il modello 'small' vuole "
              "~1 GB al picco e quelli più piccoli storpiano i titoli "
              "inglesi. Per forzarlo comunque: --asr-model tiny "
              "(o VIVAVOCE_ASR_MODEL).")

    # Parola chiave lato server (Pro): elimina il beep Android dell'ascolto
    # continuo del browser, e sente la frase che la casa ha scritto. Gruppo
    # opzionale SEPARATO da "asr", perché un motore opzionale che non si
    # installa non deve portarsi dietro quello che già funziona.
    #
    # Un motore solo, ora. openWakeWord stava qui come ripiego e se n'è
    # andato: sentiva unicamente le poche frasi inglesi per cui spedisce un
    # modello, e quei modelli sono CC-BY-NC-SA dietro un livello a pagamento.
    # Non resta un ripiego, e non serve: vosk copre ogni piattaforma
    # supportata, macOS compreso (con un pin di versione — vedi pyproject.toml
    # e il commento più sotto, che spiega perché la nota sui 32 bit NON va
    # appesa a questo gruppo).
    try:
        from pro.vosk_wake import ServerVoskWakeSessions
        from pro.vosk_wake import available as vosk_available
        from pro.vosk_wake import models_dir as vosk_models_dir
        from pro.vosk_wake import resolve_model as vosk_resolve_model
    except ImportError:
        ServerVoskWakeSessions = None

    wake_phrase_store = appdata.WakePhraseStore(data_dir)
    # The phrase store is NOT behind the guard, and deliberately: the wake
    # phrase is household configuration that the free browser engine answers
    # to as well (see audio_api._wake_phrase_get), so a build without pro/
    # still has one to read and to set.
    if ServerVoskWakeSessions is None:
        print("Parola chiave lato server non inclusa in questa build: "
              "l'ascolto continuo usa il riconoscimento del browser.")
        return transcriber, None, wake_phrase_store
    # Fetched here, before the server accepts anything, and only when the
    # package is installed and the model is genuinely absent — see
    # pro/vosk_model.py for why this cannot be lazy like the Whisper one.
    # Never for an explicit --wakeword-vosk-model: that names a directory the
    # administrator manages, and downloading over it would be answering a
    # question nobody asked.
    if (vosk_available() and not args.wakeword_no_download
            and not args.wakeword_vosk_model
            and not vosk_resolve_model(args.wakeword_lang, data_dir)):
        from pro.vosk_model import ensure_model
        ensure_model(args.wakeword_lang, data_dir)

    wakeword_sessions = ServerVoskWakeSessions(
        lang=args.wakeword_lang, data_dir=data_dir,
        phrase=wake_phrase_store.get(),
        explicit_model=args.wakeword_vosk_model)

    if wakeword_sessions.available():
        print(f"Parola chiave lato server attiva (Vosk "
              f"{args.wakeword_lang}, frase «{wake_phrase_store.get()}»): "
              f"nessun beep, e la frase è quella scelta in casa.")
    elif vosk_available():
        # Il pacchetto c'è ma il modello no: è a un download di distanza, e
        # dirlo con il percorso esatto è tutta la differenza fra «si sistema»
        # e «non funziona».
        print(f"Parola chiave lato server non attiva: manca il modello Vosk "
              f"per «{args.wakeword_lang}» in {vosk_models_dir(data_dir)} "
              f"(indicane uno con --wakeword-vosk-model, o togli "
              f"--wakeword-no-download per scaricarlo all'avvio).")
    else:
        # Senza nota sull'architettura, e non per dimenticanza: `unavailable_note`
        # parla per i gruppi che poggiano su onnxruntime, e vosk non ci poggia.
        # Spedisce wheel per linux x86_64/aarch64/armv7l, win_amd64 e — col
        # floor a 0.3.44 — macOS universal2: non resta una piattaforma
        # supportata su cui questo gruppo non si installi, quindi non c'è
        # niente da spiegare qui. Aggiungere quella nota direbbe al Pi a 32
        # bit che l'unico motore opzionale che gli funziona è impossibile.
        print("Parola chiave lato server non installata: l'ascolto continuo "
              "usa il riconoscimento del browser (col beep su Android). "
              "Per attivarla: uv sync --group wakeword-vosk")

    return transcriber, wakeword_sessions, wake_phrase_store
