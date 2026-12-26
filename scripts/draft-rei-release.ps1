#requires -Version 7.2
param(
    [Parameter(Mandatory)][string]$Version,
    [Parameter(Mandatory)][string]$Directory
)
$ErrorActionPreference = "Stop"
$folder = (Resolve-Path -LiteralPath $Directory).ProviderPath
node "$PSScriptRoot/verify-release.mjs" $Version $folder
if ($LASTEXITCODE -ne 0) { throw "Release verification failed." }
$assets = @(
    (Join-Path $folder "rei-$Version-setup.exe"),
    (Join-Path $folder "rei-windows.json")
)
$options = @("--repo", "14vrm/rei-browser", "--verify-tag", "--draft", "--title", "Rei Browser $Version")
if ($Version.StartsWith("b")) { $options += "--prerelease" }
gh release create $Version @assets @options
if ($LASTEXITCODE -ne 0) { throw "GitHub draft creation failed." }
