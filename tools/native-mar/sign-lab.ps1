#requires -Version 7.2
# MPL-2.0. Offline lab signer. Do not run in CI.
param([Parameter(Mandatory)][string]$Lab)
$ErrorActionPreference='Stop'
if ($env:CI -or $env:GITHUB_ACTIONS) {throw 'Use an isolated signing workstation'}
$Lab=(Resolve-Path -LiteralPath $Lab).Path
if (!$Lab.StartsWith("$env:LOCALAPPDATA\ReiMARLab\",[StringComparison]::OrdinalIgnoreCase)) {
    throw 'Use a new subdirectory of LocalAppData/ReiMARLab'
}
$parent=Split-Path $Lab
$target=Join-Path $Lab packages/rei-b8-win64-mar-target
$mar=Join-Path $Lab signed.mar
if (Test-Path -LiteralPath $mar) {throw 'Refusing to replace a signed package'}
foreach ($variant in 'base','target') {
    $dir=Join-Path $Lab "packages/rei-b8-win64-mar-$variant"
    $expected=if ($variant -eq 'base') {@('browser.zip')} else {@('browser.zip','signmar.exe','unsigned.mar','contents.txt')}
    $sums=Get-Content -LiteralPath "$dir/SHA256SUMS"
    foreach ($name in $expected) {
        $digest=(Get-FileHash -LiteralPath "$dir/$name" -Algorithm SHA256).Hash
        if ("$digest  ./$name" -notin $sums) {throw "Bad checksum for $name"}
    }
    if (Test-Path -LiteralPath "$Lab/$variant") {throw 'Use a fresh test directory'}
    Expand-Archive -LiteralPath "$dir/browser.zip" -DestinationPath "$Lab/$variant"
}
$bin=New-Item -ItemType Directory -Path "$Lab/signer"
Copy-Item "$Lab/target/rei/*.dll" -Destination $bin
Copy-Item -LiteralPath "$target/signmar.exe" -Destination $bin
$cert=[Security.Cryptography.X509Certificates.X509Certificate2]::CreateFromPem(
    (Get-Content "$PSScriptRoot/primary.pem" -Raw))
if ($cert.NotAfter -le (Get-Date) -or $cert.NotBefore -gt (Get-Date)) {throw 'Test certificate is outside validity'}
[IO.File]::WriteAllBytes("$Lab/primary.der",$cert.RawData)
$cred=[pscredential]::new('lab',(Get-Content "$parent/keys/secret.dpapi" | ConvertTo-SecureString))
Push-Location -LiteralPath $bin
try {
    $cred.GetNetworkCredential().Password | & ./signmar.exe -d 'sql:..\..\keys\mardb' -n 'Rei MAR lab' -s "$target/unsigned.mar" $mar
    if ($LASTEXITCODE) {throw 'Signing failed'}
    & ./signmar.exe -D "$Lab/primary.der" -v $mar
    if ($LASTEXITCODE) {throw 'Invalid MAR signature'}
    $info=& ./signmar.exe -T $mar
    if ($LASTEXITCODE -or !($info -match 'MAR channel name: reimar$') -or !($info -match 'Product version: 1\.28b8$')) {
        throw 'MAR product check failed'
    }
    Get-FileHash -Algorithm SHA256 -LiteralPath $mar
} finally {
    Pop-Location
    $cred.Password.Dispose()
}
