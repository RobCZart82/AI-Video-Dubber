# SPDX-License-Identifier: GPL-3.0-or-later
param([switch]$Bundled, [string]$VideoRoot)
$ErrorActionPreference = 'Stop'
if ($VideoRoot -and -not $Bundled) {
    throw 'Video testing requires a bundled installation'
}
Set-Location (Join-Path $PSScriptRoot '..')
$metadata = Get-Content 'dist\native-preview.json' -Raw | ConvertFrom-Json
$env:AVD_EXPECTED_BUILD_VERSION = $metadata.version
$env:AVD_EXPECTED_BUILD_CANDIDATE = if ($metadata.candidate) { '1' } else { '0' }
$folder = if ($metadata.candidate) { 'AI Video Dubber' } else { 'AI Video Dubber Preview' }
$receiptName = if ($metadata.candidate) { 'RobCZart.AIVideoDubber_is1' } else { 'RobCZart.AIVideoDubber.Preview_is1' }
$installerName = if ($metadata.candidate) { "AI-Video-Dubber-$($metadata.version)-Windows-x64.exe" } else { 'AI-Video-Dubber-Preview-x64.exe' }
$installDir = Join-Path $env:LOCALAPPDATA "Programs\$folder"
if (Test-Path $installDir) {
    throw 'An existing preview installation was found. Use a clean test machine.'
}
$installer = (Resolve-Path (Join-Path 'dist' $installerName)).Path
$hash = (Get-FileHash $installer -Algorithm SHA256).Hash.ToLowerInvariant()
if ((Get-Content "$installer.sha256" -Raw).Trim() -ne "$hash  $installerName") {
    throw 'Installer checksum mismatch'
}
try {
    $install = Start-Process $installer -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -Wait -PassThru
    if ($install.ExitCode) { throw "Installer returned $($install.ExitCode)" }
    $receipt = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$receiptName"
    $installedVersion = Get-ItemPropertyValue -Path $receipt -Name DisplayVersion
    if ($installedVersion -ne $env:AVD_EXPECTED_BUILD_VERSION) { throw 'Installed version mismatch' }
    $app = Join-Path $installDir 'AI Video Dubber.exe'
    $label = if ($metadata.candidate) { $metadata.version } else { 'Preview' }
    python -m source.installed_files "dist/AI-Video-Dubber-$label-Windows-x64-inventory.json" $installDir
    if ($LASTEXITCODE) { throw 'Installed files differ from staging' }
    $bytes = [IO.File]::ReadAllBytes($app)
    $pe = [BitConverter]::ToInt32($bytes, 0x3c)
    if ([BitConverter]::ToUInt16($bytes, ($pe + 24 + 68)) -ne 2) {
        throw 'Installed preview is not a GUI application'
    }
    $env:QT_QPA_PLATFORM = 'offscreen'
    $tests = @('--smoke-test')
    if ($Bundled) { $tests += '--bundle-smoke-test' }
    foreach ($test in $tests) {
        $process = Start-Process $app -ArgumentList $test -Wait -PassThru
        if ($process.ExitCode) { throw "$test returned $($process.ExitCode)" }
    }
    if ($VideoRoot) {
        $runtime = Join-Path $installDir '_internal\avd-runtime'
        $tools = Join-Path $runtime 'tools'
        $video = Join-Path $VideoRoot 'source.mp4'
        $output = Join-Path $VideoRoot 'candidate.mp4'
        $models = Join-Path $VideoRoot 'first-run-models'
        $report = Join-Path $VideoRoot 'workflow.json'
        $workflow = Start-Process $app -ArgumentList '--workflow-smoke-test', "`"$video`"", `
            "`"$output`"", "`"$models`"", "`"$report`"" -Wait -PassThru
        if (Test-Path $report) { Get-Content $report -Raw }
        if ($workflow.ExitCode -or -not (Test-Path $report)) {
            throw "Installed first-run workflow returned $($workflow.ExitCode)"
        }
        if (-not (Get-Content $report -Raw | ConvertFrom-Json).success) {
            throw 'Installed first-run workflow did not complete'
        }
        python packaging/test_candidate_video.py --verify-only --tools $tools --source $video --output $output
        if ($LASTEXITCODE) { throw "Installed candidate video test returned $LASTEXITCODE" }
    }
} finally {
    $uninstaller = Join-Path $installDir 'unins000.exe'
    if (Test-Path $uninstaller) {
        $remove = Start-Process $uninstaller -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -Wait -PassThru
        if ($remove.ExitCode) { throw "Uninstaller returned $($remove.ExitCode)" }
    }
}
if (Test-Path (Join-Path $installDir 'AI Video Dubber.exe')) {
    throw 'Uninstall left the preview executable behind'
}
