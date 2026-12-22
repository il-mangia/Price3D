@echo off
setlocal
set "ADB=%USERPROFILE%\AppData\Local\Android\Sdk\platform-tools\adb.exe"
set "APK=%~dp0Price3D-Android-debug.apk"
if not exist "%ADB%" goto missing
if not exist "%APK%" goto missing
echo Sblocca il telefono e accetta il debug USB se richiesto.
"%ADB%" devices -l
if /i "%~1"=="--check" exit /b 0
"%ADB%" -d install -r "%APK%"
if errorlevel 1 goto failed
echo Price3D installata. Avvio in corso...
"%ADB%" -d shell am start -W -n it.price3d/.MainActivity
if errorlevel 1 echo Avvio non riuscito. Apri Price3D dal telefono.
pause
exit /b 0
:missing
echo ADB o APK non trovato. Mantieni questo file nella cartella mobile accanto all'APK.
pause
exit /b 1
:failed
echo Installazione non completata. Verifica che ci sia un solo telefono USB collegato e autorizzato.
pause
exit /b 1
