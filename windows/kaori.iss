; Inno Setup script. Build with:  iscc /DAppVersion=1.0.0 windows\kaori.iss
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{6B0E5C9E-4F0D-4E8B-9C57-1A7D2F3B8A41}
AppName=Kaori
AppVersion={#AppVersion}
AppPublisher=Kaori
DefaultDirName={autopf}\Kaori
DefaultGroupName=Kaori
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=Kaori-{#AppVersion}-windows-x64-setup
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
UninstallDisplayIcon={app}\Kaori.exe
PrivilegesRequiredOverridesAllowed=dialog

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\Kaori\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\Kaori"; Filename: "{app}\Kaori.exe"
Name: "{autodesktop}\Kaori"; Filename: "{app}\Kaori.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Kaori.exe"; Description: "Launch Kaori"; Flags: nowait postinstall skipifsilent
