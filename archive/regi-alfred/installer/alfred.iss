; Alfréd – Inno Setup leírás (W4.2). Építés: menu.cmd -> S (vagy: ISCC.exe /DAppVer=win-x.yy /DSrc=<csomag> alfred.iss)
; Felhasználói telepítés (rendszergazda nélkül) a C:\Alfred mappába, a frissítő által használt szerkezetben:
;   C:\Alfred\aktualis\   a program (app, py, szkriptek)      C:\Alfred\frissites.cmd/.ps1   a frissítő
; Az adatok (%APPDATA%\Alfred, %LOCALAPPDATA%\Alfred\data) NEM itt vannak; az eltávolítás nem törli őket.
#ifndef AppVer
  #define AppVer "win-0.00"
#endif
#ifndef Src
  #define Src ".."
#endif
#ifndef OutDir
  #define OutDir "."
#endif

[Setup]
AppId={{6E7A1F2C-4B8D-4C1E-9A55-A1F0ED000001}
AppName=Alfréd
AppVersion={#AppVer}
AppPublisher=Alfréd (saját, helyi)
DefaultDirName={sd}\Alfred
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir={#OutDir}
OutputBaseFilename=Alfred-Setup-{#AppVer}
SetupIconFile={#Src}\alfred.ico
UninstallDisplayIcon={app}\aktualis\alfred.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "hu"; MessagesFile: "compiler:Languages\Hungarian.isl"

[Files]
Source: "{#Src}\*"; DestDir: "{app}\aktualis"; Excludes: "frissito\*,installer\*,__pycache__\*,*.pyc,jelentes-*.txt,alfred-win-log-*.txt"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#Src}\frissito\frissites.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Src}\frissito\frissites.cmd"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userdesktop}\Alfréd"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\aktualis\inditas-alfred.vbs"""; WorkingDir: "{tmp}"; IconFilename: "{app}\aktualis\alfred.ico"
Name: "{userdesktop}\Alfréd – telefon"; Filename: "{app}\aktualis\telefon.cmd"; WorkingDir: "{app}\aktualis"; IconFilename: "{app}\aktualis\alfred.ico"
Name: "{userdesktop}\Alfréd frissítése"; Filename: "{app}\frissites.cmd"; WorkingDir: "{app}"; IconFilename: "{app}\aktualis\alfred-frissites.ico"
Name: "{userprograms}\Alfred"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\aktualis\inditas-alfred.vbs"""; IconFilename: "{app}\aktualis\alfred.ico"; HotKey: ctrl+alt+a

[Run]
Filename: "{sys}\wscript.exe"; Parameters: """{app}\aktualis\inditas-alfred.vbs"""; Description: "Az Alfréd indítása most"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\aktualis\alfred-win.ps1"" -Mod Leallitas"; Flags: runhidden waituntilterminated; RunOnceId: "AlfredQuit"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\aktualis"
Type: filesandordirs; Name: "{app}\elozo"
Type: filesandordirs; Name: "{app}\_uj"

[Messages]
hu.FinishedLabel=Az Alfréd telepítése kész. Indítás: az asztali „Alfréd” ikon vagy Ctrl+Alt+A.%n%nAz adataid (ha korábban használtad) megmaradtak: %APPDATA%\Alfred és %LOCALAPPDATA%\Alfred.
