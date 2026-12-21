# Price3D

Calcolatore di preventivi per stampa 3D a filamento. Apri **desktop/Price3D.exe** su Windows x64. L'app funziona offline. La cartella mobile è riservata a sviluppi futuri.

## Primo preventivo

1. Inserisci progetto e cliente. Nella scheda Stampa inserisci quantità, tempo e grammi per **un pezzo**. Per un piatto da quattro pezzi uguali, dividi per quattro durata e materiale totali dello slicer.
2. Inserisci il peso dei supporti separatamente solo se non è già incluso nel filamento. Scarto extra e probabilità di fallimento sono due stime distinte.
3. Personalizza Macchina, Lavoro e Vendita. I valori iniziali sono un esempio e l'IVA parte da zero.
4. Salva il progetto in formato .price3d per riaprirlo. Esporta il preventivo in HTML per il cliente e usa Stampa nel browser per ottenere il PDF.

## Metodo di calcolo

- Il costo dei due materiali comprende lo scarto percentuale. L'energia usa potenza media in kW per ore e costo per kWh.
- La tariffa macchina somma acquisto diviso vita utile, manutenzione e spese orarie di laboratorio.
- Per una probabilità di fallimento p tra 0 e 1 escluso, le ristampe aggiungono p / (1 − p) volte il costo di materiali, energia e macchina. Si assume che ogni tentativo fallito consumi quanto una stampa completa.
- Progettazione, preparazione, imballo e spedizione si contano una volta. Componenti e finitura si moltiplicano per la quantità.
- L'imponibile è il costo totale × (1 + ricarico) × (1 − sconto) / (1 − commissione), con percentuali espresse in frazioni. La commissione è sull'imponibile. Il guadagno stimato sottrae costi e commissioni dall'imponibile.
- I costi intermedi conservano le frazioni di centesimo. Imponibile, commissione e IVA si arrotondano ai centesimi. Gli importi mostrati per voce e per pezzo possono differire di un centesimo dalla ripartizione esatta.

## Sviluppo

Servono Rust stabile per Windows x64 MSVC, Visual Studio Build Tools con C++ e Windows SDK. Da desktop esegui `cargo test --release --locked` e `cargo build --release --locked`. La compilazione produce `target/release/Price3D.exe`. Copialo in desktop per aggiornare la versione distribuita.
