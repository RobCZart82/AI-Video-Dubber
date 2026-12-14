[Setup]
AppId=RobCZart.AIVideoDubber.Preview
AppName=AI Video Dubber Preview
AppVersion=0.1.7.1
VersionInfoVersion=0.1.7.1
DefaultDirName={localappdata}\Programs\AI Video Dubber Preview
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=AI-Video-Dubber-Preview-x64
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\AI Video Dubber.exe

[Files]
Source: "..\dist\AI Video Dubber\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userprograms}\AI Video Dubber Preview"; Filename: "{app}\AI Video Dubber.exe"
