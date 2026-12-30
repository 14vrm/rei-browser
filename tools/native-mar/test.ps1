#requires -Version 7.2
# MPL-2.0. Run with Python 3.11+ and psutil in an isolated local test directory.
param([Parameter(Mandatory)][string]$Lab,
      [Parameter(Mandatory)][ValidateSet('good','bad','digest','stale','offline','interrupt','timer','multi','truncated','endpoint','migration','workspace','ui','uierror')][string]$Case)
$ErrorActionPreference='Stop'
$Lab=(Resolve-Path -LiteralPath $Lab).Path
if (!$Lab.StartsWith("$env:LOCALAPPDATA\ReiMARLab\",[StringComparison]::OrdinalIgnoreCase)) {
    throw 'Use a new subdirectory of LocalAppData/ReiMARLab'
}
$build = (Select-String -LiteralPath "$Lab/target/rei/application.ini" -Pattern '^BuildID=([0-9]{14})$').Matches.Groups[1].Value
$mar=Join-Path $Lab signed.mar
if ($Case -in 'bad','digest') {
    $bytes=[IO.File]::ReadAllBytes($mar)
    $bytes[100]=$bytes[100] -bxor 1
    [IO.File]::WriteAllBytes("$Lab/bad.mar",$bytes)
}
if ($Case -eq 'bad') {
    $mar=Join-Path $Lab bad.mar
    $manifest="bad.json"
} else {
    $manifest="manifest.json"
}
& "$PSScriptRoot/sign-metadata.ps1" -Mar $mar -Build $build | Set-Content -Encoding utf8NoBOM "$Lab/$manifest"
$run=$Case+[guid]::NewGuid().ToString('N')
$parent=Split-Path $Lab
$pem=Join-Path $Lab 'keys/https-temp.pem'
[void][IO.Directory]::CreateDirectory("$Lab/keys")
$handle=[IO.File]::Open($pem,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try {
    $root=[Security.Cryptography.RSA]::Create(3072)
    $leaf=[Security.Cryptography.RSA]::Create(2048)
    $start=[DateTimeOffset]::UtcNow.AddMinutes(-5)
    $end=$start.AddHours(2)
    $padding=[Security.Cryptography.RSASignaturePadding]::Pkcs1
    $req=[Security.Cryptography.X509Certificates.CertificateRequest]::new("CN=Rei local test root",$root,"SHA256",$padding)
    $req.CertificateExtensions.Add([Security.Cryptography.X509Certificates.X509BasicConstraintsExtension]::new($true,$true,0,$true))
    $ca=$req.CreateSelfSigned($start,$end)
    $request=[Security.Cryptography.X509Certificates.CertificateRequest]::new("CN=127.0.0.1",$leaf,"SHA256",$padding)
    $san=[Security.Cryptography.X509Certificates.SubjectAlternativeNameBuilder]::new()
    $san.AddIpAddress([Net.IPAddress]::Loopback)
    $request.CertificateExtensions.Add($san.Build())
    $server=$request.Create($ca,$start,$end,[Security.Cryptography.RandomNumberGenerator]::GetBytes(16))
    [IO.File]::WriteAllText("$Lab/fixture.pem",$server.ExportCertificatePem())
    [IO.File]::WriteAllText("$Lab/fixture-ca.b64",[Convert]::ToBase64String($ca.RawData))
    $tls=[Text.Encoding]::ASCII.GetBytes($leaf.ExportPkcs8PrivateKeyPem())
    $handle.Write($tls,0,$tls.Length)
    [Array]::Clear($tls)
    $handle.Dispose()
    python -B -X utf8 -u "$PSScriptRoot/accept.py" $run $Case $Lab *> "$Lab/$run.log"
    if ($LASTEXITCODE) {throw "Failed. See $Lab/$run.log"}
    Write-Output "Passed $Lab/$run.log"
} finally {
    foreach ($obj in $root,$leaf,$ca,$server) {if ($obj) {$obj.Dispose()}}
    $handle.Dispose()
    if (Test-Path -LiteralPath $pem) {Remove-Item -LiteralPath $pem}
}
