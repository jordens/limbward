[Setup]
AppName=Limbward
AppPublisher=Limbward contributors
AppPublisherURL=https://github.com/jordens/grazetrace
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\Limbward
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
DisableProgramGroupPage=yes
OutputDir=..\build\installer
OutputBaseFilename=Limbward-{#AppVersion}-windows-x64
UninstallDisplayIcon={app}\Limbward.exe

[Files]
Source: "..\build\desktop\Limbward\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userprograms}\Limbward"; Filename: "{app}\Limbward.exe"; Parameters: "--open"

[Run]
Filename: "{app}\Limbward.exe"; Parameters: "--open"; Description: "Open Limbward"; Flags: postinstall nowait skipifsilent
