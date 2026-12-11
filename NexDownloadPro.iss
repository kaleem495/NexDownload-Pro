#define MyAppName "NexDownload Pro"
#define MyAppVersion "0.3.0"
#define MyAppPublisher "NexDownload Pro contributors"
#define MyAppExeName "NexDownloadPro.exe"

[Setup]
AppId={{D6B0C81C-88D1-4F53-9C75-9E9E1B4B5B22}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\NexDownload Pro
DefaultGroupName={#MyAppName}
OutputDir=release
OutputBaseFilename=NexDownloadPro-Setup-x64
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
WizardStyle=modern
PrivilegesRequired=admin
UninstallDisplayIcon={app}\{#MyAppExeName}

[Files]
Source: "dist\NexDownloadPro.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "extension\*"; DestDir: "{app}\Chrome Extension"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\NexDownload Pro"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\NexDownload Pro"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch NexDownload Pro"; Flags: postinstall nowait skipifsilent
