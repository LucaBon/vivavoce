#!/bin/sh
# Entrypoint del container Vivavoce.
#
# Al primo avvio genera un certificato TLS self-signed in $VIVAVOCE_DATA_DIR
# (volume persistente: il browser chiede di accettarlo una volta sola, non a
# ogni riavvio del container), poi lancia il server web locale. Tutta la
# configurazione passa per variabili d'ambiente — vedi docker-compose.yml.
# I vecchi nomi SQUEEZESAY_* restano letti come ripiego per un rilascio.
set -eu

DATA_DIR="${VIVAVOCE_DATA_DIR:-${SQUEEZESAY_DATA_DIR:-/data}}"
PORT="${VIVAVOCE_PORT:-${SQUEEZESAY_PORT:-8730}}"
HTTPS="${VIVAVOCE_HTTPS:-${SQUEEZESAY_HTTPS:-1}}"
CERT_HOSTS="${VIVAVOCE_CERT_HOSTS:-${SQUEEZESAY_CERT_HOSTS:-}}"
LMS_URL="${VIVAVOCE_LMS:-${SQUEEZESAY_LMS:-}}"
PLAYER="${VIVAVOCE_PLAYER:-${SQUEEZESAY_PLAYER:-}}"
MATERIAL_URL="${VIVAVOCE_MATERIAL_URL:-${SQUEEZESAY_MATERIAL_URL:-}}"
# Nessun gemello SQUEEZESAY_: queste opzioni sono nate dopo il rebrand.
BACKEND="${VIVAVOCE_BACKEND:-}"
BACKEND_URL="${VIVAVOCE_BACKEND_URL:-}"
LIBRARY="${VIVAVOCE_LIBRARY:-}"
LIBRARY_URL="${VIVAVOCE_LIBRARY_URL:-}"

mkdir -p "$DATA_DIR"

# Lo stato persistente del server (licenza, kid-safe) vive nello stesso
# volume del certificato.
set -- --host 0.0.0.0 --port "$PORT" --data-dir "$DATA_DIR"

# HTTPS attivo di default: senza, il microfono del browser funziona solo su
# localhost e il container non servirebbe a molto. VIVAVOCE_HTTPS=0 per HTTP.
if [ "$HTTPS" != "0" ]; then
    # --renew-within: non solo la PRIMA generazione. Il certificato del server
    # dura 800 giorni (iOS e macOS rifiutano di più — vedi tools/make_cert.py,
    # dove la scadenza era fissa al 2034 fino a questo rilascio), quindi una
    # condizione "i file non ci sono" significava che un'installazione in
    # container smetteva di funzionare da sola dopo poco più di due anni, senza
    # niente che la rinnovasse. La CA locale viene riusata, quindi il rinnovo
    # non chiede di reinstallare niente sui telefoni; e il tool lascia stare
    # qualunque certificato non abbia firmato lui (chi monta il proprio).
    #
    # Non fatale: un rinnovo fallito non deve impedire l'avvio con il
    # certificato che c'è già, che fino alla scadenza va benissimo.
    if [ -n "$CERT_HOSTS" ]; then
        python /app/tools/make_cert.py --out "$DATA_DIR" --renew-within 30 \
            --hosts "$CERT_HOSTS" || CERT_RENEW_FAILED=1
    else
        python /app/tools/make_cert.py --out "$DATA_DIR" --renew-within 30 \
            || CERT_RENEW_FAILED=1
    fi
    if [ -n "${CERT_RENEW_FAILED:-}" ]; then
        echo "Certificato: rinnovo non riuscito, proseguo con quello presente."
    fi
    if [ ! -f "$DATA_DIR/cert.pem" ] || [ ! -f "$DATA_DIR/key.pem" ]; then
        echo "Nessun certificato in $DATA_DIR e non sono riuscito a generarlo."
        exit 1
    fi
    set -- "$@" --cert "$DATA_DIR/cert.pem" --key "$DATA_DIR/key.pem"
fi

[ -n "$LMS_URL" ] && set -- "$@" --lms "$LMS_URL"
[ -n "$PLAYER" ] && set -- "$@" --player "$PLAYER"
[ -n "$BACKEND" ] && set -- "$@" --backend "$BACKEND"
[ -n "$BACKEND_URL" ] && set -- "$@" --backend-url "$BACKEND_URL"
# I token NON si passano come argomenti: la riga di comando di un processo la
# legge chiunque possa fare `ps` (nel container, e sull'host per i namespace
# che lo consentono), e finisce nei dump di debug. cli.py li legge già da
# VIVAVOCE_BACKEND_TOKEN / VIVAVOCE_LIBRARY_TOKEN, che sono nell'ambiente di
# questo script e quindi in quello del server. Niente da aggiungere: basta non
# ripeterli qui.
[ -n "$LIBRARY" ] && set -- "$@" --library "$LIBRARY"
[ -n "$LIBRARY_URL" ] && set -- "$@" --library-url "$LIBRARY_URL"
[ -n "$MATERIAL_URL" ] && set -- "$@" --material-url "$MATERIAL_URL"

# exec: python prende il posto di questa shell, così il SIGTERM di docker stop
# arriva al server. Da solo non bastava: a un PID 1 il kernel non consegna un
# segnale che il processo non gestisce, e ogni stop finiva in SIGKILL dopo i
# 10 secondi di attesa. Lo gestisce cli.stop_on_sigterm.
# -u: stdout non bufferizzato anche dove le ENV non arrivano al processo
# (es. sotto s6-overlay nell'add-on Home Assistant) — senza, `docker logs`
# non mostrerebbe la riga "Pronto: https://..." finché il processo è vivo.
exec python -u /app/localvoice/server.py "$@"
