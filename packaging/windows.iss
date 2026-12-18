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
#if GetEnv("AVD_INSTALLER_CANDIDATE") == "1"
  #define ProductId "RobCZart.AIVideoDubber"
  #define ProductName "AI Video Dubber"
  #define InstallFolder "AI Video Dubber"
  #define OutputName "AI-Video-Dubber-" + BuildVersion + "-Windows-x64"
#else
  #define ProductId "RobCZart.AIVideoDubber.Preview"
  #define ProductName "AI Video Dubber Preview"
  #define InstallFolder "AI Video Dubber Preview"
  #define OutputName "AI-Video-Dubber-Preview-x64"
#endif
[Setup]
AppId={#ProductId}
AppName={#ProductName}
AppVersion={#BuildVersion}
VersionInfoVersion={#VersionNumber}
DefaultDirName={localappdata}\Programs\{#InstallFolder}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename={#OutputName}
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\AI Video Dubber.exe

[Files]
Source: "..\dist\AI Video Dubber\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userprograms}\{#ProductName}"; Filename: "{app}\AI Video Dubber.exe"
