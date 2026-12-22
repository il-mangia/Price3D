# Standalone debug build for Windows with Android SDK 36 and Rust 1.100.1.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Push-Location "$PSScriptRoot/.."
$previous = $env:RUSTC_BOOTSTRAP
try {
    $sdk = if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { "$HOME/AppData/Local/Android/Sdk" }
    $bt = "$sdk/build-tools/36.0.0"
    $platform = "$sdk/platforms/android-36/android.jar"
    $lld = "$(rustc --print sysroot)/lib/rustlib/x86_64-pc-windows-msvc/bin/rust-lld.exe"
    $work = 'target/apk'
    New-Item -ItemType Directory -Force "$work/res/drawable-nodpi","$work/classes","$work/package" | Out-Null
    $env:RUSTC_BOOTSTRAP='pricing'
    foreach ($pair in @('arm64-v8a:aarch64','x86_64:x86_64')) {
        $abi,$arch=$pair.Split(':')
        $lib="$work/package/lib/$abi"
        New-Item -ItemType Directory -Force $lib | Out-Null
        rustc --crate-name pricing --target "$arch-linux-android" --crate-type cdylib --emit=obj -C panic=abort -A dead_code -O offline/pricing.rs -o "$work/$abi.o"
        & $lld -flavor gnu -shared -soname libprice3d.so --no-undefined -z max-page-size=16384 -z noexecstack --strip-all -o "$lib/libprice3d.so" "$work/$abi.o"
    }
    Copy-Item ../desktop/assets/Logo.png "$work/res/drawable-nodpi/logo.png"
    $manifest=(Get-Content app/src/main/AndroidManifest.xml -Raw).Replace('<manifest ','<manifest package="it.price3d" ').Replace('<application ','<application android:extractNativeLibs="true" ')
    Set-Content "$work/AndroidManifest.xml" $manifest -Encoding utf8
    & "$bt/aapt2.exe" compile --dir "$work/res" -o "$work/res.zip"
    & "$bt/aapt2.exe" link -A ../shared -I $platform --manifest "$work/AndroidManifest.xml" --min-sdk-version 26 --target-sdk-version 36 --version-code 3 --version-name 2.2.0-debug -o "$work/raw.apk" "$work/res.zip"
    javac -encoding UTF-8 --release 17 -classpath $platform -d "$work/classes" offline/Core.java offline/Pricing.java offline/PhotoReader.java app/src/main/java/it/price3d/MainActivity.java app/src/main/java/it/price3d/QuoteExport.java
    jar cf "$work/classes.jar" -C "$work/classes" .
    java -cp "$bt/lib/d8.jar" com.android.tools.r8.D8 --min-api 26 --lib $platform --output "$work/package" "$work/classes.jar"
    jar uf "$work/raw.apk" -C "$work/package" classes.dex -C "$work/package" lib
    & "$bt/zipalign.exe" -f -P 16 4 "$work/raw.apk" "$work/aligned.apk"
    $key="$work/debug.keystore"
    if (!(Test-Path $key)) {
        keytool -genkeypair -keystore $key -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 -storepass android -keypass android -dname "CN=Android Debug,O=Price3D,C=IT"
    }
    $apk='Price3D-Android-debug.apk'
    java -jar "$bt/lib/apksigner.jar" sign --ks $key --ks-pass pass:android --key-pass pass:android --v4-signing-enabled false --out $apk "$work/aligned.apk"
    java -jar "$bt/lib/apksigner.jar" verify --verbose $apk
    & "$bt/zipalign.exe" -c -P 16 4 $apk
    & "$bt/aapt.exe" dump badging $apk | Select-String 'package:|sdkVersion|targetSdkVersion|native-code|launchable-activity'
    Get-FileHash $apk
} finally {
    $env:RUSTC_BOOTSTRAP=$previous
    Pop-Location
}
