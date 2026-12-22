# Price3D per Android

Prima versione di prova per Android 8 o successivo, su telefoni ARM64 ed emulatori x86-64. Il modulo Rust riusa direttamente i calcoli, il formato dei progetti e l'esportazione HTML della versione desktop. L'interfaccia Android è scritta in Java e comunica con Rust tramite JNI. Il progetto va compilato dalla copia completa del repository.

## Aggiornamento locale su Windows

Per aggiornare la build locale con lo stesso certificato, collega il telefono e avvia `Installa-Price3D.cmd` dalla cartella mobile. Lo script usa `Price3D-Android-debug.apk` e mantiene i dati con `adb install -r`. Per ricompilare questa variante usa `./offline/build.ps1` da PowerShell 7 e conserva la chiave privata in `target/apk/debug.keystore`. Questa variante usa Rust per i calcoli e Java per file, foto ed esportazione. Apre il formato Price3D/3. Per convertire i file 2.0, aprili e salvali prima sul desktop.

## Ottenere l'APK da GitHub

Apri **Actions → Price3D Android** e seleziona **Run workflow** per compilare manualmente. Al termine scarica **Price3D-Android** da **Artifacts**, estrai lo ZIP e apri `Price3D-debug.apk` sul telefono.

L'APK è firmato per i test. Il workflow non crea una release e non pubblica su Google Play. La chiave di debug può cambiare a ogni esecuzione. Prima di disinstallare una build per sostituirla, salva la bozza in un file esterno con **Progetto → Salva**.

## Uso e collaudo

- Tocca **Progetto** per modificare nome, cliente e foto. Nel menu **File** puoi creare, aprire, salvare o esportare. L'importazione accetta file fino a 24 MiB. L'app conserva la bozza quando va in pausa.
- In **Stampe** inserisci 55 g di PLA a 20 €/kg, durata 2:00 e una ripetizione.
- In **Macchina** lascia le tariffe iniziali. In **Extra e lavoro** imposta 0,1 ore di lavoro.
- In **Preventivo** verifica il ricarico del 100% e applica 0,25 € di sconto. Il totale atteso è **9,26 €**, senza IVA.
- In **Preventivo → Logo aziendale** importa un logo. La copia resta nei dati privati dell’app anche cambiando progetto, fino alla rimozione o alla cancellazione dei dati. Usa **Esporta PDF** o **Esporta HTML** e verifica logo, foto, totale e le tre avvertenze in fondo. Riapri il file .price3d sul desktop e confronta i risultati.

## Compilazione locale

Usa JDK 17, Gradle 8.13, Rust stabile e Android SDK con `ANDROID_HOME` configurato. Installa i componenti con i seguenti comandi dalla cartella `mobile`.

```sh
sdkmanager "platforms;android-36" "build-tools;35.0.0" "ndk;28.2.13676358"
rustup target add aarch64-linux-android x86_64-linux-android
cargo install cargo-ndk --locked
cargo test --locked
gradle :app:assembleDebug
```

Gradle compila le librerie Rust per entrambe le architetture e inserisce il logo desktop. L'APK si trova in `app/build/outputs/apk/debug/app-debug.apk`. Per installarlo su un dispositivo con debug USB autorizzato usa `adb install -r app/build/outputs/apk/debug/app-debug.apk`.

Il test in `tests/Smoke.java` verifica il collegamento Java–Rust sul computer di compilazione. Il workflow lo esegue prima di creare l'APK.
