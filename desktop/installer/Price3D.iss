#define Version "2.2.0"
#define Repo "https://github.com/il-mangia/Price3D"

[Setup]
AppName=Price3D
AppVersion={#Version}
AppPublisher=il-mangia
AppPublisherURL={#Repo}
AppSupportURL={#Repo}/issues
VersionInfoVersion={#Version}.0
VersionInfoDescription=Installazione di Price3D
DefaultDirName={localappdata}\Programs\Price3D
DefaultGroupName=Price3D
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=..\assets\Price3D.ico
UninstallDisplayIcon={app}\Price3D.exe
Compression=lzma2/max
SolidCompression=yes
OutputBaseFilename=Price3D-Setup-{#Version}
#ifdef SmokeTest
AppId=Price3D-Isolated-Test
OutputDir=..\target\setup-test
CreateUninstallRegKey=no
CloseApplications=no
#else
AppId={{28da4984-3657-4e43-94dc-13f21540d517}
OutputDir=..
CloseApplications=yes
CloseApplicationsFilter=Price3D.exe
#endif

[Languages]
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"

[Files]
Source: "..\Price3D.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion

#ifndef SmokeTest
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Icons]
Name: "{userprograms}\Price3D"; Filename: "{app}\Price3D.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\Price3D"; Filename: "{app}\Price3D.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Price3D.exe"; Description: "Avvia Price3D"; Flags: nowait postinstall skipifsilent
#endif
