#define BuildVersion GetEnv("AVD_BUILD_VERSION")
#define VersionNumber GetEnv("AVD_VERSION_NUMBER")
#if BuildVersion == ""
  #undef BuildVersion
  #define BuildVersion "0.1.10-dev"
#endif
#if VersionNumber == ""
  #undef VersionNumber
  #define VersionNumber "0.1.10"
#endif
[Setup]
AppId=RobCZart.AIVideoDubber.Preview
AppName=AI Video Dubber Preview
AppVersion={#BuildVersion}
VersionInfoVersion={#VersionNumber}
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
