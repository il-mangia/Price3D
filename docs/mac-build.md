# Compilazione macOS

Price3D compila per l'architettura host (Apple Silicon o Intel x86_64). La build produce `Price3D.app` in `desktop/`, firmato in modo locale (ad-hoc).

## Passi

1. Da `desktop/` esegui:

   ```sh
   cargo test --release --locked
   cargo build --release --locked
   ```

2. Crea l'icona `.icns` da `assets/Logo.png`. `sips` e `iconutil` sono già in macOS; nessun file extra serve:

   ```sh
   ICONSET=build/Price3D.iconset
   mkdir -p "$ICONSET"
   for s in 16 32 64 128 256 512; do
     sips -z $s $s assets/Logo.png --out "$ICONSET/icon_${s}x${s}.png"
     sips -z $((s*2)) $((s*2)) assets/Logo.png --out "$ICONSET/icon_${s}x${s}@2x.png"
   done
   iconutil -c icns "$ICONSET" -o Price3D.icns
   ```

3. Assembla il bundle:

   ```sh
   APP=Price3D.app
   rm -rf "$APP"
   mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
   cp target/release/Price3D "$APP/Contents/MacOS/"
   cp Price3D.icns "$APP/Contents/Resources/Price3D.icns"
   cp build/Info.plist "$APP/Contents/Info.plist"
   codesign --force --sign - "$APP"
   ```

   `Info.plist` è in `desktop/build/Info.plist`; aggiorna `CFBundleShortVersionString` e `CFBundleVersion` alla versione di `Cargo.toml` a ogni release.

4. Verifica l'avvio:

   ```sh
   open Price3D.app
   ```

## Note

- Il bundle è firmato ad-hoc (`codesign -s -`): eseguibile senza avvisi solo sul Mac che lo ha compilato. Su un altro Mac Gatekeeper lo blocca al primo avvio (autorizzarlo dalle Preferenze di Sicurezza o trascinarlo in Applicazioni). Per distribuire a terzi serve un account Apple Developer e una firma Developer ID.
- La build sopra produce un binario per Apple Silicon. Per Intel x86_64 aggiungi `--target x86_64-apple-darwin` a `cargo build` (il toolchain deve essere installato con `rustup target add x86_64-apple-darwin`).
