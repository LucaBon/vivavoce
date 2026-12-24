# Changelog

Le modifiche che contano per chi installa **Vivavoce** come app di Home
Assistant. Il changelog completo del progetto — comprese le parti che
riguardano solo Docker o l'esecuzione da sorgente — è
[CHANGELOG.md](https://github.com/LucaBon/vivavoce/blob/main/CHANGELOG.md)
nella radice del repository.

Il formato segue [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) e le
versioni [SemVer](https://semver.org/lang/it/). La versione dell'app coincide
sempre con quella del progetto: l'immagine viene compilata dal tag
`v<versione>`, non da un branch.

## [Non rilasciato]

### Cambiato

- **Il microfono a tocco è gratuito**, anche finita la prova Pro. Usa il
  riconoscimento vocale del browser: Chrome, o Safari su iPhone. Parola chiave,
  più stanze, kid-safe e voci di lettura restano Pro.

### Corretto

- **`/?qualcosa` apre Vivavoce**, non la pagina dell'LMS. Lo stesso per le
  altre pagine dell'app aperte con una query string.

- **Una richiesta rifiutata non rovina più la successiva** sulla stessa
  connessione, come quelle che passano da un reverse proxy.

- **Una parola chiave non salvata non sparisce più.** Se il server non
  risponde o non riesce a salvarla, resta su quel dispositivo, e la pagina
  dice quale frase vale lì e quale nel resto della casa.

- **L'ascolto sul server dice quando non può sentire.** Se la parola chiave
  non è nel suo vocabolario, anche se scelta prima di attivare Pro, o se il
  modello non si carica, la pagina lo spiega invece di sembrare in ascolto.

## [0.9.0] - 2026-12-23

### Aggiunto

- **Un audiolibro riparte da dove era rimasto.** «metti l'audiolibro X» e
  «riprendi il libro X» leggono il punto d'ascolto di Audiobookshelf, e mentre
  il libro suona Vivavoce ve lo salva ogni mezzo minuto: da lì riparte anche
  l'app sul telefono. Su LMS un libro in un file unico parte invece
  dall'inizio, e la risposta lo dice.

- **Un audiolibro si attraversa per capitoli.** «capitolo successivo»,
  «capitolo precedente» e «a che capitolo sono», nelle cinque lingue. Il
  riquadro «In riproduzione» mostra titolo, autore, capitolo e copertina.

### Modificato

- **La pagina si legge meglio**, anche con il telefono in orizzontale e senza
  mouse. Le impostazioni sono divise in Ascolto, Musica, Risposta e Pro.

- **«in camera» con due camere chiede quale**, invece di suonare nella prima
  dell'elenco. Vale anche per il campo `room` dell'API.

### Corretto

- **Molte frasi di tutti i giorni ora sono capite:** «metti la prossima
  canzone», «smetti di suonare», «cosa suona adesso», «metti il volume a 30»,
  «vorrei ascoltare …», «vai avanti di 1 minuto e 30 secondi», «stop tra un
  quarto d'ora», e i comandi che finiscono con «grazie» o «per favore». Il
  blueprint passa anche «vorrei ascoltare X» e «cosa suona»: chi lo usa deve
  reimportarlo.

- **Kid-safe guarda chi suona, non solo cosa è stato chiesto.** Un album o un
  brano di un artista bloccato partiva se la frase non lo nominava. E «blocca
  Eminem per favore» ora blocca Eminem: i nomi salvati male vanno tolti e
  riaggiunti.

- **Un impianto bloccato non fa più aspettare 10 secondi a ogni frase**, e un
  artista con molti brani non dà più un falso «non riesco a contattare
  l'impianto».

- **«avanti» non esclude più per un giorno un servizio che funziona.**

- **Nessun comando perso o eseguito due volte.** Una frase detta mentre il
  comando precedente è in corso resta nella casella.

- **`cert_hosts` vale anche dopo il primo avvio.** Basta riavviare l'app: non
  serve più cancellare il certificato.

- **Attivare una chiave Pro nuova non viene più annullato** dal controllo
  periodico della vecchia.

- **La pagina di configurazione passa all'app** appena trova l'impianto,
  invece di ricaricarsi all'infinito. E la ricerca dell'impianto non riempie
  più la rete di pacchetti.

## [0.8.0] - 2026-09-23

### Aggiunto

- **Gli audiolibri si chiedono a voce.** Con un Audiobookshelf collegato
  (`library`), «metti l'audiolibro Lo Hobbit» — o «leggimi il libro …», e le
  stesse frasi in inglese, tedesco, francese e spagnolo — cerca il libro e ne
  mette in coda i capitoli, in ordine, sull'impianto che già suona. Se il
  primo risultato somiglia poco a quello che hai detto, prima chiede «Intendi
  l'audiolibro …?»: un libro dura ore, e partire col libro sbagliato in
  silenzio è proprio l'errore che l'app promette di non fare. Un libro
  bloccato dal kid-safe non viene trovato né nominato. «Metti il libro della
  giungla», senza «audiolibro», resta una canzone.

- **«Vai avanti di 30 secondi», «torna indietro di un minuto».** Il salto
  dentro il brano, nelle cinque lingue: secondi o minuti, a cifre o a parole.
  Senza un'unità di tempo «avanti» e «indietro» restano brano successivo e
  precedente. Il salto si ferma all'inizio del brano e un secondo prima della
  fine.

  Non ancora: capitoli, velocità di lettura e «riprendi il libro da dove ero
  rimasto».

## [0.7.0] - 2026-09-18

### Aggiunto

- **Un catalogo di audiolibri accanto all'impianto.** Tre opzioni nuove —
  `library`, `library_url`, `library_token` — collegano un Audiobookshelf che
  si ascolta **attraverso** l'impianto che già hai: i libri da lì, gli
  altoparlanti da qui. All'avvio l'app dice quante librerie di libri vede, o
  perché non le vede.

  Per ora è **solo il collegamento**: nessuna frase raggiunge ancora un libro,
  e quelle arrivano nei prossimi passi. Senza `library` non cambia niente.
  Due cose da sapere subito: i file li scarica l'impianto, non Home Assistant,
  quindi l'indirizzo dev'essere l'IP di rete e non `localhost`; e la chiave API
  finisce negli indirizzi in coda sull'impianto, quindi va creata per un utente
  di Audiobookshelf che può solo ascoltare.

- **Vivavoce può sapere da che stanza gli hai parlato.** Il comando
  `POST /api/v1/command` accetta un campo `room`, e il blueprint di Home
  Assistant può riempirlo con l'**area** del dispositivo che ha sentito la
  frase: in cucina non serve più dire «in cucina». Una stanza detta nella frase
  batte comunque quella d'origine — chiedere il salotto stando in cucina è
  un'intenzione, non un errore. Richiede Pro (multi-stanza); senza, il campo
  viene ignorato e non rifiutato.

### Corretto

- **Un elenco aperto non si mangia più la richiesta dopo.** «Quali brani dei
  Pink Floyd», poi «metti Money for Nothing dei Dire Straits»: partiva
  «Money», quello dell'elenco, e l'elenco resta scegliibile per cinque minuti.
  Ora una frase che porta altro contenuto è una richiesta nuova.

- **«Tra un'ora e mezza» sono novanta minuti, non sessanta.** Il timer di
  spegnimento leggeva solo l'inizio della durata e partiva mezz'ora corto,
  senza dirlo. Valgono ora anche «due ore e mezza», «un'ora e venti minuti» e
  le forme equivalenti in tutte e cinque le lingue.

- **Gli ordinali con l'accento sono di nuovo una scelta.** Con un elenco
  aperto, «troisième», «fünfte» e «séptima» detti da soli non venivano
  riconosciuti.

- **Un titolo col punto dentro non viene più spezzato in due.** «Riproduco Mr.
  Brightside» tornava come «Riproduco Mr da TIDAL. Brightside.»

- **Quello che l'impianto non sa fare, adesso lo dice.** Un sistema musicale
  senza catalogo rispondeva «non riesco a contattare l'impianto» — una bugia
  su un impianto che risponde benissimo. E le frasi che mandano a riconnettere
  un plugin non dicono più «Apri le impostazioni di LMS» a chi ha un Music
  Assistant.

- **Music Assistant: i brani della tua libreria, e gli album giusti.** Con la
  sorgente «auto» un brano locale rispondeva «Errore interno»; il kid-safe non
  riconosceva l'artista di un album; una risposta malformata diventava un
  errore interno invece di un guasto normale.

- **Spotify: scegliere da un elenco suona il brano scelto**, e «metti Time
  dall'album X» suona quel brano invece dell'album intero.

- **Fermare la musica non fa più sparire TIDAL per un giorno.** Bastava
  saltare due brani e premere stop perché il servizio risultasse «non
  collegato» per 24 ore. Un player scollegato non è più un servizio
  scollegato, e non basta più a finire la configurazione al posto tuo.

- **Due frasi dette insieme non si mescolano più**, e una risposta non parla
  più la lingua della richiesta precedente.

- **Un comando non viene più eseguito due volte** quando la risposta si
  perdeva per strada: volume, salto brano e aggiunte alla coda non si ripetono.

- **Il PIN del kid-safe non sparisce più** se il file di stato non si riesce a
  leggere durante un salvataggio.

- **Un campo dell'API con il tipo sbagliato riceve una risposta.** I template
  YAML di Home Assistant rendono in modo disinvolto: un `lang` che arrivava
  come lista faceva cadere la connessione senza risposta.

- **Un Audiobookshelf che risponde a sproposito non impedisce più l'avvio.**
  La musica non c'entra niente con i libri.

### Sicurezza

- **La pagina di configurazione non cambia più un server che non è suo da
  cambiare**, e un indirizzo scritto nella casella non presta più la propria
  origine al resto della pagina.

- **La CA locale non può più firmare per qualunque sito.** Il certificato
  generato al primo avvio vale ora solo per indirizzi privati e nomi locali,
  e dura meno. Chi ha già installato la CA sui propri dispositivi la deve
  reinstallare dopo l'aggiornamento.

- **Una porta esposta su internet non consegna più l'impianto a chi la
  trova**, e la pagina non si fida più di ciò che non ha scritto lei.

## [0.6.0] - 2026-09-14

### Rimosso

- **L'app non è più offerta per le macchine ARM a 32 bit (armv7).** Home
  Assistant ha tolto il supporto a tutte le architetture a 32 bit con la
  2025.12, e da allora non ricostruisce più la base su cui questa app veniva
  compilata lì: è ferma al novembre 2025 su ogni versione di Alpine, e
  dall'ultima non esiste proprio. Continuare a dichiarare armv7 voleva dire
  offrirla a macchine che non possono più riceverla: su un sistema a 32 bit,
  da quella versione, il Supervisor non aggiorna più le proprie informazioni
  sugli aggiornamenti, quindi lì non arrivano né app nuove né versioni nuove
  di quelle già installate.

  Chi è su un Raspberry Pi a 32 bit non resta senza Vivavoce: il progetto si
  installa lo stesso da sorgente o con un'immagine Docker costruita in casa,
  parola chiave lato server compresa — vosk pubblica la wheel a 32 bit. È
  l'app di Home Assistant, e solo lei, a non essere più proposta.

## [0.5.0] - 2026-09-12

### Aggiunto

- **L'app può ora pilotare Music Assistant, non solo un LMS.** Tre opzioni
  nuove: `backend` (`lms`, il default, oppure `musicassistant`), `backend_url`
  — l'indirizzo del server, porta 8095 — e `backend_token`, il token che crei
  in Music Assistant sotto Impostazioni → Profilo. Music Assistant non si
  annuncia sulla rete come fa un LMS, quindi l'indirizzo va scritto: senza,
  l'app si ferma all'avvio dicendolo, invece di cercare per sempre qualcosa
  che non risponderà.

  Vale la pena anche se non hai una Squeezebox. Music Assistant pilota da sé
  altoparlanti DLNA, Chromecast, Sonos e AirPlay: puntandogli Vivavoce quelli
  diventano lettori a cui parlare, e resta tutto quello per cui Vivavoce
  esiste — «metti Comfortably Numb dei Pink Floyd» fa partire *quel* disco, e
  se chiedi un brano attribuito all'artista sbagliato te lo dice invece di
  suonarne un altro in silenzio.

  Due cose non ci sono, e sono assenze dichiarate: il pannello Material Skin
  dentro la pagina (è un plugin di LMS, quindi non esiste altrove) e l'indice
  per anno, per cui «musica degli anni '80» ripiega su una playlist del
  servizio di streaming. Con `backend: lms` non cambia nulla.

### Modificato

- **La pagina di configurazione non dice più di accendere una Squeezebox a
  chi non ne ha.** Mentre aspetta, la pagina nomina il sistema che stai
  davvero usando: cosa accendere, che indirizzo ha e su che porta risponde. Con
  Music Assistant ricorda anche di controllare il token, perché un token
  scaduto e un server spento, da lì, si somigliano troppo. E un indirizzo
  scritto come solo IP viene completato con la porta giusta del backend
  scelto: prima diventava sempre `:9000`, cioè un indirizzo che sembra giusto
  e non risponde mai.

## [0.4.0] - 2026-08-27

### Aggiunto

- **Vivavoce dice di essere una macchina.** Sotto il microfono c'è ora una
  riga — «Assistente automatico: stai parlando con un software, non con una
  persona» — e, se hai acceso la lettura ad alta voce o l'ascolto continuo,
  una frase detta una volta a inizio sessione. È l'articolo 50(1) del
  Regolamento (UE) 2024/1689 (AI Act), applicabile dal 2 agosto 2026 a
  qualunque sistema che interagisce direttamente con delle persone, e vale
  anche per il software già distribuito. La voce che diventa testo passa
  sempre da un modello neurale — quello del browser, o Whisper sul tuo server
  con l'installazione Pro — quindi l'obbligo è nostro. L'avviso sta accanto ai
  comandi e non nelle impostazioni, e non si può spegnere: un avviso che si
  raggiunge solo da un menu non è un avviso.
  La valutazione completa, articolo per articolo, è in
  [docs/ai-act.md](https://github.com/LucaBon/vivavoce/blob/main/docs/ai-act.md).
  Chi usa Vivavoce in casa non ha obblighi propri.

### Modificato

- **Kid-safe dice perché una canzone è rifiutata, non quanti anni hai.**
  «Questa canzone c'è, ma non è adatta alla tua età» dichiarava di sapere una
  cosa che il filtro non può sapere: qui dentro niente riconosce chi parla. La
  decisione sono tre fatti — kid-safe è acceso, *questo dispositivo* non ha
  digitato il PIN negli ultimi quindici minuti, un termine della lista
  corrisponde — e riguardano un apparecchio e un elenco, non una persona. Ora
  il messaggio dice il motivo vero, che è anche quello su cui puoi agire.

- **Il certificato TLS viene rinnovato a ogni avvio**, non più generato solo
  quando manca. Il certificato del server dura 800 giorni (iOS e macOS
  rifiutano di più), il che trasformava «genera se assente» in una scadenza
  senza nessuno che la rinnovasse. Vengono riemessi solo i certificati firmati
  dalla nostra CA, e la CA viene riusata: **non devi reinstallare niente sui
  telefoni**. In cambio l'app scrive nella sua cartella dati a ogni avvio.

- **Il controllo dell'host vale ora anche in lettura.** Prima lo faceva solo
  la scrittura, quindi la protezione contro il DNS rebinding non copriva
  nessuna pagina leggibile. **Se raggiungi Vivavoce con un nome DNS tuo,
  mettilo in `VIVAVOCE_ALLOWED_HOSTS`**: una configurazione così ora riceve un
  403 sulla pagina stessa, mentre prima la pagina si apriva e fallivano solo i
  comandi. Non smette di funzionare nulla che funzionasse — la scrittura ha
  sempre richiesto la stessa lista — ma il guasto è più rumoroso.

### Corretto

- **`https: false` viene finalmente rispettato.** L'app legge le sue opzioni
  con `jq -r '.[$k] // empty'`, e `//` scarta `false` esattamente come una
  chiave assente: `https` è l'unica opzione booleana che esponiamo, quindi era
  l'unica a farne le spese.

- **Il blocco a cinque tentativi del PIN ne permetteva molti di più.** La
  verifica leggeva il contatore, passava ~100 ms in PBKDF2 e solo dopo lo
  incrementava, senza niente che tenesse insieme le due cose: ogni richiesta
  arrivata prima della prima scrittura vedeva zero tentativi.

- **`kidsafe.json` aveva due scrittori e nessun lucchetto in comune**: la parte
  PIN e la parte lista leggevano e riscrivevano tutto il file, e chi leggeva
  per primo scriveva per ultimo, perdendo in silenzio le modifiche dell'altro.
  Un salvataggio che fallisce ora lo dice, invece di sparire.

- **«metti X in cucina» non sposta più la musica di tutti gli altri.**

- **Spegnere l'ascolto continuo chiude anche la registrazione che aveva
  aperto.** Prima quella arrivava fino al suo limite di trenta secondi,
  trascriveva e — con l'invio automatico, che l'ascolto continuo implica —
  rispondeva a quel che si stava dicendo in stanza, molto dopo che il pannello
  si era spento dicendo «tocca il microfono».

- **A trial scaduto sparisce tutto il blocco dell'ascolto continuo**, non solo
  il paragrafo di spiegazione: scelta del motore, campo della parola chiave e
  suggerimenti restavano a schermo sotto una casella appena disattivata.

- **La parola chiave sceglie la frase che la contiene**, non una qualsiasi più
  lunga del frammento spurio che il riconoscitore aveva lasciato in mano.

- **Una parola chiave lato server che non trova il suo modello non si dichiara
  più attiva** e poi non riconosce niente.

- **Un'installazione scaduta non si sente più dire a ogni avvio che ha quattordici
  giorni di prova freschi.**

- **Il service worker non conserva più una pagina di errore come se fosse
  l'app**: un 403, un 404 o un 500 potevano prendere il posto di quel che
  l'installazione aveva messo da parte.

- **La barra di avanzamento sopravvive a perdere il brano sotto il dito**: il
  controllo ogni cinque secondi, un cambio di scheda o una richiesta fallita
  potevano azzerarne lo stato a trascinamento iniziato.

- **Un decennio non viene più letto con la voce sbagliata**: l'anno finiva fra
  i nomi stranieri della frase, e in «1985» non c'è niente su cui indovinare
  una lingua, così «Ho messo qualcosa del 1985» si spezzava a metà in inglese.

## [0.3.0] - 2026-08-26

### Aggiunto

- **14 giorni di Pro completo alla prima installazione**, microfono incluso:
  nessuna chiave, nessun account, nessuna chiamata di rete. La finestra è un
  timestamp nello storage persistente dell'app, aperto al primo avvio, quindi
  svuotare i dati del browser non la fa ripartire. Alla scadenza i comandi
  scritti continuano a funzionare come prima: non si rompe e non si cancella
  niente.
- **Richieste vaghe che suonano qualcosa, e lo dicono.** «metti qualcosa di
  rilassante», «musica per cena», «metti un po' di jazz», «musica anni
  ottanta», la musica di Natale, quella strumentale. Parte dai generi della
  tua libreria e ripiega sulle playlist del servizio di streaming solo se in
  casa non c'è niente. Ogni risposta rilegge cosa ha messo, e «un'altra»
  cambia. Le richieste che *nominano* un brano, un album o un artista non
  cambiano di una virgola: lì non si indovina.
- **Gestione della coda**: «aggiungi X alla coda», «metti X dopo questa»,
  «svuota la coda», «cosa c'è in coda».
- **Preferiti e radio**: «riproduci i preferiti», «metti la radio X». Usa i
  preferiti di LMS, non un plugin radio specifico, quindi funziona con le
  stazioni che hai già salvato comunque le hai salvate.
- **Setup guidato del certificato**, che su Home Assistant è il punto in cui
  si perde più gente: la pagina si apre su `https://<ip>:8730` e il browser ci
  mette davanti «la connessione non è privata». Il pannello *"Installa come
  app"* ora riconosce quella situazione, si apre da solo, mostra i due
  passaggi per **il tuo** dispositivo e verifica che abbiano funzionato — la
  verifica non è una supposizione: un browser rifiuta di registrare un service
  worker su un certificato non fidato, quindi una registrazione riuscita *è*
  la prova che la CA è installata.
- **`POST /api/v1/command`, un'API documentata** ([docs/api.md](https://github.com/LucaBon/vivavoce/blob/main/docs/api.md)):
  un'automazione, uno script o un blueprint di Home Assistant può mandare una
  frase e ricevere una risposta strutturata — `needs_choice` dice che Vivavoce
  ha fatto una domanda invece di suonare, `conversation_id` nomina la sessione
  a cui appartiene una lista numerata — senza leggere il sorgente per capire
  cosa significano i campi. Il vecchio `POST /command` continua a funzionare.
- **Segnalazione di una frase non capita**: il pulsante salva il report sul
  tuo dispositivo e apre una issue GitHub precompilata da rivedere prima di
  inviarla. L'app non manda niente da sola.

### Corretto

- **Un apostrofo non nasconde più un nome bloccato al filtro bambini.** Prima
  di controllare la lista, il testo viene normalizzato e gli apostrofi vengono
  tolti — di proposito, perché il riconoscitore scrive «dont stop me now» e il
  titolo è *Don't Stop Me Now*. Togliendoli, però, le parole vicine si saldano
  e il termine bloccato non ha più un confine su cui corrispondere: una lista
  con *Eminem* non vedeva più "Eminem's Greatest Hits", una con *Estasi* non
  vedeva più "L'Estasi dell'Oro". Con l'elisione — l', dell', un', sull' — in
  italiano bastava un articolo per rendere irraggiungibile un nome bloccato, e
  gli album erano il caso peggiore, perché il titolo è l'unico campo in cui un
  risultato in streaming porta un nome. Ora vengono controllate entrambe le
  grafie, e un «ass» bloccato continua a non corrispondere a «bassista».

- **Le canzoni con «di», «della» o «by» nel titolo si riproducono di nuovo.**
  L'ultimo connettore di una richiesta viene letto come confine fra titolo e
  artista, ed è quello che fa trovare «Stand By Me by Ben E. King» — ma
  inventava un artista per ogni titolo che ne contenesse uno: «Cuore di Vetro»
  diventava *Cuore* di *Vetro*, «Notte Prima degli Esami» diventava *Notte
  Prima* di *Esami*. Da quando l'app dice che l'artista chiesto non è fra i
  risultati, le due cose insieme trasformavano «metti Cuore di Vetro» in «Non
  ho trovato Cuore di Vetro», con il brano giusto in cima all'elenco. Una
  richiesta che corrisponde per intero a un titolo, connettore compreso, ora
  viene presa per il titolo che è. Anche i titoli che *iniziano* con un
  connettore perdevano la prima parola — «By the Way» cercava "the Way" — e non
  succede più.

- `/command`, `/kidsafe`, `/player` e `/license` non chiudono più la
  connessione quando ricevono un corpo JSON che non è un oggetto (`null`, un
  numero, una stringa, una lista).

- **Un rifiuto non fa più partire la musica nella stanza sbagliata.** L'app
  prova più trascrizioni del riconoscitore, fermandosi alla prima che funziona,
  e un rifiuto sembrava qualcosa da riprovare. Così «metti Beatles in salotto»
  senza Pro veniva rifiutato, e poi la seconda trascrizione — «metti Beatles»,
  senza il nome della stanza — passava accanto al rifiuto appena dato e faceva
  partire la musica dove puntava il selettore, senza dire perché. Kid-safe
  aveva lo stesso buco: un cantante bloccato poteva essere richiesto finché una
  grafia non passava. I rifiuti che riguardano *chi sta chiedendo* — niente
  Pro, non sei il genitore, non adatto a chi ascolta — ora chiudono il turno;
  quelli che riguardano le *parole* si riprovano come prima.

- **Le risposte sulla lista dei brani bloccati non nominano più una stanza.**
  «blocca Eminem in salotto» rispondeva «Ok, ho bloccato Eminem in Salotto»,
  che descrive una lista per stanza che non esiste: la lista vale per tutta la
  casa.

- `ok`, nella risposta di `POST /api/v1/command`, dice davvero se il comando è
  stato eseguito: alcuni rifiuti venivano marcati come riusciti.

## [0.2.0] - 2026-08-21

### Modificato

- **SqueezeSay si chiama Vivavoce e lo slug è cambiato** (`squeezesay` →
  `vivavoce`): per il Supervisor questa è un'app **nuova**. Chi aveva la
  vecchia deve disinstallarla, aggiungere di nuovo il repository
  (`https://github.com/LucaBon/vivavoce`) e installare **Vivavoce**. Il
  vecchio `/data` non viene migrato: l'avviso del certificato va accettato
  un'altra volta e la chiave di licenza va reinserita (consuma una delle 5
  attivazioni).
- Le variabili d'ambiente sono `VIVAVOCE_*`. I vecchi nomi `SQUEEZESAY_*`
  funzionano **solo per questa versione**, stampando un avviso.

### Aggiunto

- **Inglese come seconda lingua**, e il supporto a **Qobuz** accanto a TIDAL.
- **Pannello "sta suonando"**: copertina, titolo/artista/album, spia
  play/pausa, trasporto, barra di avanzamento trascinabile e cursore del
  volume.
- **Multi-room** (Pro): un comando può scegliere la stanza al volo — «metti
  Time **in cucina**», «pausa in salotto» — e il «metti la 2» che segue resta
  in quella stanza.
- **Timer di spegnimento**: «spegni tra 30 minuti», «annulla il timer».
- **Kid-safe** (Pro): blocklist protetta da PIN, applicata lato server per
  ogni dispositivo della rete, modificabile a voce o dalle impostazioni.
- **Spia di stato di LMS**: il LED in testata diventa rosso, con un messaggio
  leggibile, quando il music server non risponde.
- **Vivavoce Pro**: licenza una tantum che sblocca microfono, parola chiave,
  voci di read-back e kid-safe. Attivazione una volta sola online, poi in
  cache: offline non disattiva niente. Il core — comandi scritti, ricerca,
  riproduzione, trasporto — resta gratuito ed è AGPL-3.0.
- **Riconoscimento vocale locale** (Pro): trasformare la voce in testo sul
  tuo server invece che nel cloud del browser. **Non è nell'immagine di questa
  app** — pesa centinaia di MB e vuole CPU che un Home Assistant condiviso non
  ha da regalare — quindi qui il microfono usa il riconoscimento del browser.
  Per averlo, l'immagine Docker con `--build-arg ASR=1`.

## [0.1.0] - 2026-07-14

- Prima versione dell'app, pubblicata con lo slug `squeezesay`: la web app
  vocale in italiano per LMS/Squeezebox/Daphile installabile in un click su
  Home Assistant OS/Supervised, con auto-discovery di LMS e certificato TLS
  generato al primo avvio nello storage persistente.
