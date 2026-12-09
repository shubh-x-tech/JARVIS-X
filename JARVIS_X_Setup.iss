#define MyAppName "JARVIS X"
#define MyAppVersion "0.2.0"
#define MyAppExeName "JARVIS X.exe"

[Setup]
AppId={{A71F9D22-5C41-4B8A-9D73-2E6C8F1A4B50}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\JARVIS X
DefaultGroupName=JARVIS X
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir=RELEASES\NEW_VERSION
OutputBaseFilename=JARVIS X Setup
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "RELEASES\NEW_VERSION\dist\JARVIS X\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\JARVIS X"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\JARVIS X"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch JARVIS X"; Flags: postinstall nowait skipifsilent
