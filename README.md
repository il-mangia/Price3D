<p align="center"><img src="desktop/assets/Logo.png" width="128" alt="Logo Price3D" /></p>

# Price3D 2.2

Su Windows x64 avvia **desktop/Price3D-Setup-2.2.0.exe** per installare Price3D nel tuo profilo. Troverai Price3D nel menu Start. Puoi scegliere se aggiungere un collegamento sul desktop. Chiudi Price3D prima di aggiornarlo o disinstallarlo dalle impostazioni di Windows. Per usare la versione portatile apri **desktop/Price3D.exe**. Su macOS ricompila il bundle **Price3D.app** seguendo [docs/mac-build.md](docs/mac-build.md); la build è per l'architettura host. Il preventivatore funziona offline. La versione [Android](mobile/README.md) condivide il motore Rust con il desktop.

## Preparare un preventivo

1. Inserisci progetto e cliente. Con **+ Immagine** scegli una foto PNG, JPEG o WebP. Puoi sostituirla o rimuoverla. Il programma incorpora una copia PNG con lato massimo di 1600 pixel nel progetto e nei preventivi PDF e HTML.
2. In **Stampe** inserisci una riga per file o piatto. Usa il peso totale indicato dallo slicer, supporti e spurghi compresi. Inserisci le ore in decimali o come h:mm. Ripetizioni moltiplica peso e durata del piatto.
3. In **Macchina** verifica le tariffe. La potenza è in kW. Ad esempio 350 W corrispondono a 0,35 kW. Per disattivare l'ammortamento imposta a zero la vita utile.
4. In **Extra e lavoro** inserisci le ore manuali totali e aggiungi gli accessori, ognuno con quantità e costo unitario.
5. In **Preventivo** imposta ricarico percentuale e sconto in euro. Puoi indicare mittente, contatti, data, numero e note.
6. In **Preventivo → Logo aziendale → Importa logo** seleziona un PNG, JPEG o WebP. Il logo viene salvato per il tuo utente, separatamente dalla foto e dal progetto. Puoi sostituirlo o rimuoverlo. Su Windows si trova in `%LOCALAPPDATA%\Price3D\azienda.png` e su macOS in `~/Library/Application Support/Price3D/azienda.png`.
7. **Salva progetto** crea un file .price3d modificabile. **Esporta PDF** genera direttamente il preventivo A4. **Esporta HTML** mantiene la versione per il browser. Le avvertenze in `shared/avvertenze.txt` compaiono nel programma e in entrambi i formati. Conserva la cartella shared quando compili le app.

I progetti 2.0 vengono ricalcolati. Le percentuali di scarto e fallimento vengono sommate, la progettazione passa agli extra, lo sconto diventa un importo fisso e le vecchie commissioni e imposte sono escluse. Verifica gli importi prima di salvare in formato 3.

## Calcoli

Il modello segue Calcolatore B60–B70. Le tariffe iniziali sono quelle dell'esempio. Peso, ore e sconto partono da zero.

- Filamento = grammi × prezzo al kg / 1000 per ciascuna stampa.
- Energia = ore × kW × tariffa. Ammortamento = ore × costo macchina / vita utile. Manutenzione = ore × costo orario.
- Scarti = percentuale sulla somma delle quattro voci precedenti. Gli accessori si aggiungono una volta ai costi vivi.
- Costo completo = costi vivi + ore di lavoro × tariffa. Prezzo di vendita = costo completo + ricarico. Totale = prezzo di vendita − sconto.
- Il margine considera il totale dopo lo sconto. Gli importi intermedi mantengono la precisione fino alla visualizzazione.

Il test workbook verifica il caso da 55 g a 20 €/kg, due ore di stampa e 0,1 ore di lavoro. Costo 4,75544 €, prezzo 9,51088 €, totale 9,26088 € con sconto di 0,25 €.

## Compilazione

### Windows

Servono Rust stabile per Windows x64 MSVC, Visual Studio Build Tools con C++ e Windows SDK. Da desktop esegui `cargo test --release --locked` e `cargo build --release --locked`. Copia `target/release/Price3D.exe` in desktop per aggiornare la versione distribuita.

Per creare il pacchetto di installazione, apri installer/Price3D.iss con Inno Setup 6 e compila dopo aver aggiornato il binario portatile. Verifica che la versione nello script corrisponda a Cargo.toml. Per collaudare in una cartella temporanea senza collegamenti né registrazione del programma usa ISCC con /DSmokeTest.

### macOS

Segui [docs/mac-build.md](docs/mac-build.md): compila con `cargo build --release --locked`, genera `Price3D.icns` da `assets/Logo.png`, assembla `Price3D.app` e firmalo ad-hoc con `codesign`. La build eseguita produce un binario Apple Silicon già compilato in `desktop/Price3D.app`.
