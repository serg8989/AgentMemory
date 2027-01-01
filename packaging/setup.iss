#define Version "0.3.0"
[Setup]
AppId=AgentMemory.Local
AppName=AgentMemory
AppVersion={#Version}
AppPublisher=serg8989
AppPublisherURL=https://github.com/serg8989/AgentMemory
AppSupportURL=https://github.com/serg8989/AgentMemory/issues
DefaultDirName={localappdata}\Programs\AgentMemory
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
DisableDirPage=yes
OutputDir=..\dist
OutputBaseFilename=AgentMemory-{#Version}-Windows-x64-Setup
Compression=lzma2
SolidCompression=yes
SetupIconFile=AgentMemory.ico
UninstallDisplayIcon={app}\AgentMemory.ico
WizardStyle=modern
LicenseFile=..\LICENSE
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
[Files]
Source: "..\build\app\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\AgentMemory"; Filename: "{app}\python.exe"; Parameters: "-I -X utf8 -m agentmemory ui"; WorkingDir: "{app}"; IconFilename: "{app}\AgentMemory.ico"
[Run]
Filename: "{app}\python.exe"; Parameters: "-I -X utf8 -m agentmemory ui"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,AgentMemory}"; Flags: nowait postinstall skipifsilent
