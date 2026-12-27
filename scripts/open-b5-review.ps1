# Local helper for the last encrypted Windows review build. No key material is copied.
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][string]$Cms,
  [string]$Destination = "$env:USERPROFILE\Downloads\Rei-b5-review",
  [string]$Key = "$env:LOCALAPPDATA\ReiBuildReview\b5\review.key"
)
$ErrorActionPreference = "Stop"
$openssl = "$env:ProgramFiles\Git\usr\bin\openssl.exe"
if (!(Test-Path -LiteralPath $openssl)) { $openssl = (Get-Command openssl.exe).Source }
if (!(Test-Path -LiteralPath $Key -PathType Leaf)) { throw "Original local review key missing" }
if ((Get-FileHash -LiteralPath $Cms -Algorithm SHA256).Hash -ne '15208052C7FD8B055EC61978C302490F60A55403CB5CDC126C96FC6389FCBDB9') {
  throw "Expected review.cms from Windows Actions run 52091637953"
}
if (Test-Path -LiteralPath $Destination) { throw "Choose a new destination to avoid overwriting an existing copy" }
$folder = New-Item -ItemType Directory -Path $Destination
$zip = Join-Path $folder.FullName 'rei-b5-win64.zip'
& $openssl cms -decrypt -binary -inform DER -in $Cms -inkey $Key -out $zip
if ($LASTEXITCODE -ne 0) { throw "OpenSSL decryption failed" }
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne '1D0027FB80DA069B4BB9441B99C93D7F6ED62B9CB2A12FDEE90C5B1C1573384C') {
  throw "Unexpected archive digest"
}
Expand-Archive -LiteralPath $zip -DestinationPath $folder.FullName
$ini = Join-Path $folder.FullName 'rei\application.ini'
if (!(Select-String -LiteralPath $ini -Pattern '^SourceStamp=6be30080d34751219cb4b4f367552d4ebb599736$')) {
  throw "Unexpected source revision"
}
$launcher = Join-Path $folder.FullName 'Start Rei b5.cmd'
@"
@echo off
if not exist "%~dp0test-profile" mkdir "%~dp0test-profile"
if not exist "%~dp0test-profile" exit /b 1
start "" "%~dp0rei\rei.exe" -no-remote -profile "%~dp0test-profile"
"@ | Set-Content -LiteralPath $launcher -Encoding Ascii
Write-Output "Run $launcher to use a separate test profile."
