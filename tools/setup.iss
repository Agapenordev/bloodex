; The Windows installer, built with Inno Setup: iscc /DVersion=1.2.3 tools\setup.iss
; Installs for the current user, so it never asks for an administrator. Bloodex updates itself in place.
[Setup]
AppId=Bloodex
AppName=Bloodex
AppVersion={#Version}
AppPublisher=Bloodex
AppPublisherURL=https://bloodex.org
DefaultDirName={localappdata}\Programs\Bloodex
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableProgramGroupPage=yes
DisableDirPage=yes
DisableReadyPage=yes
WizardStyle=modern
SetupIconFile=..\assets\bloodex.ico
UninstallDisplayIcon={app}\bloodex.exe
OutputDir=..\target\release
OutputBaseFilename=bloodex-setup
Compression=lzma2

[Files]
Source: "..\target\release\bloodex.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Bloodex"; Filename: "{app}\bloodex.exe"
Name: "{autodesktop}\Bloodex"; Filename: "{app}\bloodex.exe"; Tasks: desktop

[Tasks]
Name: desktop; Description: "Add a desktop shortcut"; Flags: unchecked

[Run]
Filename: "{app}\bloodex.exe"; Description: "Open Bloodex"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\bloodex.exe.old"
