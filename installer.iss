; Inno Setup script for AeroPoint.
; Build the PyInstaller output first (dist\AeroPoint\), then compile with:
;   ISCC.exe installer.iss
; The finished installer is written to installer_output\AeroPointSetup-<version>.exe

#define MyAppName "AeroPoint"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "AeroPoint"
#define MyAppExeName "AeroPoint.exe"

[Setup]
AppId={{6E9C7B0A-2E5A-4E7C-9E9E-2E9C0F6B7F3A}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir=installer_output
OutputBaseFilename=AeroPointSetup-{#MyAppVersion}
SetupIconFile=assets\aeropoint.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "dist\AeroPoint\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
