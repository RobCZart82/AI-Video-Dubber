# SPDX-License-Identifier: GPL-3.0-or-later
param([Parameter(Mandatory = $true)][string]$Root)
$ErrorActionPreference = 'Stop'
if (Test-Path $Root) { throw 'Choose a new test directory' }
New-Item -ItemType Directory -Path $Root | Out-Null

function Get-TestFile([string]$Url, [string]$Name, [string]$Sha256) {
    $path = Join-Path $Root $Name
    Invoke-WebRequest -Uri $Url -OutFile $path
    if ((Get-FileHash $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Sha256) {
        throw "Unexpected checksum for $Name"
    }
    return $path
}

$whisper = Get-TestFile 'https://github.com/ggml-org/whisper.cpp/releases/download/b5907/whisper-bin-x64.zip' `
    'whisper.zip' 'ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b'
$ffmpeg = Get-TestFile 'https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip' `
    'ffmpeg.zip' 'b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd'
$speech = Get-TestFile 'https://raw.githubusercontent.com/ggml-org/whisper.cpp/45acbbae461c975622bdb6093176b6ddabd1b9ff/samples/jfk.wav' `
    'jfk.wav' '59dfb9a4acb36fe2a2affc14bacbee2920ff435cb13cc314a08c13f66ba7860e'

$whisperDir = Join-Path $Root 'whisper'
$ffmpegDir = Join-Path $Root 'ffmpeg'
Expand-Archive $whisper $whisperDir
Expand-Archive $ffmpeg $ffmpegDir
$tools = Join-Path $Root 'tools'
New-Item -ItemType Directory -Path $tools | Out-Null
foreach ($name in @('whisper-cli.exe', 'whisper-vad-speech-segments.exe')) {
    Copy-Item (Join-Path $whisperDir "Release\$name") $tools
}
Get-ChildItem (Join-Path $whisperDir 'Release') -File | Where-Object {
    $_.Name -like 'ggml*.dll' -or $_.Name -eq 'whisper.dll'
} | Copy-Item -Destination $tools
foreach ($name in @('ffmpeg.exe', 'ffprobe.exe')) {
    Copy-Item (Join-Path $ffmpegDir "ffmpeg-9.1-essentials_build\bin\$name") $tools
}

$source = Join-Path $Root 'source.mp4'
& (Join-Path $tools 'ffmpeg.exe') -nostdin -v error -f lavfi -i 'color=c=black:s=320x180:r=24' `
    -i $speech -map '0:v:0' -map '1:a:0' -c:v mpeg4 -c:a aac -shortest `
    -metadata:s:a:0 'language=eng' $source
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $source)) { throw 'Could not create the test video' }
