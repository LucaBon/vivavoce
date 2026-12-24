# Vivavoce — app per Home Assistant

Controllo vocale **in italiano** per un impianto LMS / Squeezebox / Daphile
(TIDAL e Qobuz inclusi): di' «metti Comfortably Numb dei Pink Floyd» e parte *quel*
brano — o ricevi una domanda onesta, mai un brano sbagliato in silenzio.
L'app esegue la web app locale di [Vivavoce](https://github.com/LucaBon/vivavoce):
nessun cloud, nessun account, i comandi restano nella tua rete.

## Installazione

1. **Impostazioni → App → Store → ⋮ → Repository** e aggiungi
   `https://github.com/LucaBon/vivavoce`. (Su Home Assistant precedente a
   2026.2, quando le app si chiamavano *add-on*, la voce di menu è
   **Componenti aggiuntivi**.)
2. Installa **Vivavoce** e avvialo. Di norma non serve configurare nulla:
   LMS viene rilevato automaticamente sulla LAN (UDP) e viene usato il primo
   player trovato.
3. Apri `https://<ip-di-home-assistant>:8730` da telefono/tablet/PC sulla
   stessa rete e accetta **una volta** l'avviso del certificato (necessario:
   il microfono del browser richiede HTTPS). Meglio ancora: dal pannello
   **"📱 Installa come app"** della pagina scarica `/ca.pem` e installala come
   certificato CA — lucchetto verde, niente avvisi, e la pagina si installa
   come **app vera** (PWA) sul telefono.

   La CA locale può firmare **solo** per indirizzi privati e nomi locali
   (`.local`, `.lan`, `.home.arpa`…): installarla non dà a nessuno il potere
   di fingersi un sito. La sua chiave privata, `/data/ca-key.pem`, finisce
   però nei backup di Home Assistant come tutto il resto di `/data`: chi
   tiene i backup fuori casa la escluda. Se la tua CA è stata creata da una
   versione precedente a questa nota, l'app lo scrive nel log a ogni avvio e
   non la sostituisce da sola — le istruzioni per cambiarla sono in
   [DEPLOY.md](https://github.com/LucaBon/vivavoce/blob/main/DEPLOY.md).

Poi parla (o scrivi), in italiano: «metti l'album The Wall», «dalla mia musica
metti Aerosmith», «quali album ho di Yes» → «metti la 2», «pausa», «alza il
volume», «cosa sta suonando».

## Opzioni

| Opzione | Significato | Default |
|---|---|---|
| `https` | `false` = solo HTTP (il microfono funziona solo su localhost) | `true` |
| `port` | porta di ascolto | `8730` |
| `lms_url` | URL di LMS, es. `http://192.168.1.50:9000` | auto-discovery |
| `player` | MAC del player da comandare | il primo trovato |
| `cert_hosts` | SAN extra nel certificato (IP/nomi, separati da virgola) | — |
| `material_url` | URL del link "Material Skin" nella pagina | `<lms>/material/` |
| `backend` | quale sistema musicale pilotare: `lms` o `musicassistant` | `lms` |
| `backend_url` | dove trovarlo quando non è un LMS, es. `http://192.168.1.50:8095` | — |
| `backend_token` | token di accesso del backend | — |
| `library` | un catalogo di audiolibri da ascoltare sull'impianto qui sopra: `audiobookshelf` | — |
| `library_url` | dove trovarlo, es. `http://192.168.1.50:13378` | — |
| `library_token` | la chiave API del catalogo | — |

### Music Assistant invece di LMS

Metti `backend: musicassistant`, l'indirizzo del server in `backend_url`
(porta 8095) e in `backend_token` un token creato in Music Assistant sotto
**Impostazioni → Profilo**. Music Assistant non si annuncia su UDP 3483, così
l'indirizzo va indicato: senza, l'app si ferma subito dicendolo.

Vale la pena saperlo perché Music Assistant pilota da sé altoparlanti DLNA,
Chromecast, Sonos e AirPlay: puntandogli Vivavoce, quelli diventano player
comandabili a voce senza altro da installare. Due differenze rispetto a un
LMS: il pannello Material Skin non c'è (è un plugin di LMS) e non esiste un
indice per anno, quindi «musica degli anni '80» ripiega su una playlist del
servizio di streaming invece di pescare dalla libreria.

Il certificato TLS viene generato al **primo avvio** nello storage persistente
dell'app, quindi l'avviso del browser va accettato una sola volta. Se
aggiungi un indirizzo a `cert_hosts` dopo il primo avvio, basta riavviare
l'app: il certificato viene riemesso con il nuovo indirizzo. Chi ha installato
la CA (`/ca.pem`) non deve fare niente, purché sia un indirizzo di casa e non
un nome su Internet (vedi `DEPLOY.md`); gli altri rivedranno l'avviso una volta.

### Audiobookshelf accanto all'impianto

`library: audiobookshelf`, `library_url` (porta 13378) e `library_token` (una
chiave API da **Impostazioni → API Keys**) collegano un catalogo di audiolibri
che si ascolta *attraverso* LMS o Music Assistant: i libri da lì, gli
altoparlanti da qui.

> [!IMPORTANT]
> **Per ora è solo il collegamento.** Nessuna frase raggiunge ancora un libro:
> all'avvio l'app dice quante librerie vede, e finisce lì. Le frasi arrivano
> nei prossimi passi. Senza `library` non cambia niente.

Due cose da sapere già adesso. I file li scarica l'impianto, non Home
Assistant, quindi `library_url` dev'essere l'**IP di rete** e non `localhost`.
E la chiave API finisce negli indirizzi in coda sull'impianto, perché un hi-fi
non sa mandare un'intestazione: creala per un utente che può solo ascoltare.

## Requisiti

- Un LMS/Daphile sulla stessa rete con almeno un player attivo (per TIDAL:
  plugin TIDAL installato e loggato) — oppure un server Music Assistant, vedi
  sopra.
- L'app usa la **rete host** (rende immediata l'auto-discovery UDP e mette
  gli IP giusti nel certificato; senza, la discovery ripiega comunque su una
  scansione unicast della rete).
- Il microfono a tocco è gratuito e usa il riconoscimento vocale del browser:
  serve Chrome (su iPhone, Safari). Con Edge spesso quel servizio non risponde e
  Firefox non ce l'ha: la pagina lo dice. La casella di testo funziona ovunque.

## Note

- L'app scarica il codice dal **tag** corrispondente alla sua versione
  (`v<versione di config.yaml>`), non da un branch: due build della stessa
  versione, oggi e fra sei mesi, danno lo stesso identico codice. Un update
  dell'app ricompila dal tag nuovo.
- I motori opzionali (riconoscimento vocale locale, parola chiave lato
  server) **non** sono nell'immagine dell'app: pesano centinaia di MB e
  vogliono CPU che un Home Assistant condiviso non ha da regalare. Su HA il
  microfono usa quindi il riconoscimento del browser. Per averli, usa
  l'immagine Docker con `--build-arg ASR=1` / `--build-arg WAKEWORD=1`
  (vedi DEPLOY.md).
- **Cos'è IA qui e cosa no.** IA è la parte che trasforma la voce in testo: su
  Home Assistant è il riconoscimento del browser (quindi Google su
  Chrome/Android, Apple su Safari/iOS — vedi
  [PRIVACY.md](https://github.com/LucaBon/vivavoce/blob/main/PRIVACY.md)).
  Tutto ciò che decide *cosa hai chiesto* non lo è: sono regole scritte a mano,
  nessun LLM, nessun modello che impara da te, nessun profilo di chi parla.
  Poiché riconosce il parlato, Vivavoce è un sistema di IA ai sensi dell'AI Act
  e te lo dice a schermo; la valutazione completa è in
  [docs/ai-act.md](https://github.com/LucaBon/vivavoce/blob/main/docs/ai-act.md).
  Chi la usa in casa non ha obblighi propri.
- Problemi o idee: https://github.com/LucaBon/vivavoce/issues
