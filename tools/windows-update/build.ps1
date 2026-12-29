#requires -Version 7.4
using namespace System.Security.Cryptography
using namespace System.Security.Cryptography.X509Certificates
param([string]$Run, [string]$BaseZip, [int]$Port)
$ErrorActionPreference = 'Stop'
if ($Run -notmatch '^run-[a-f0-9]{32}$' -or $Port -lt 1024 -or $Port -gt 65535) { throw 'Invalid lab' }
$dir = Join-Path $env:LOCALAPPDATA "ReiB8Lab/$Run"
New-Item -ItemType Directory -Path $dir | Out-Null
$signer = [RSA]::Create(3072)
$tls = [RSA]::Create(3072)
try {
    $request = [CertificateRequest]::new('CN=127.0.0.1', $tls, [HashAlgorithmName]::SHA256, [RSASignaturePadding]::Pkcs1)
    $san = [SubjectAlternativeNameBuilder]::new()
    $san.AddIpAddress([ipaddress]::Loopback)
    $request.CertificateExtensions.Add($san.Build())
    $now = [DateTimeOffset]::UtcNow
    $cert = $request.CreateSelfSigned($now.AddMinutes(-2), $now.AddHours(6))
    $public = $signer.ExportParameters($false)
    @{
        Endpoint = "https://127.0.0.1:$Port/"
        Leaf = $cert.GetCertHashString([HashAlgorithmName]::SHA256)
        Modulus = [Convert]::ToBase64String($public.Modulus)
        Exponent = [Convert]::ToBase64String($public.Exponent)
    } | ConvertTo-Json -Compress | python "$PSScriptRoot/package.py" $dir $BaseZip
    if ($LASTEXITCODE) { throw 'Application build failed' }
    $id = Get-Content -Raw "$dir/target"
    $zip = Get-Item "$dir/$id.zip"
    $hash = (Get-FileHash $zip.FullName -Algorithm SHA256).Hash
    $alg = [HashAlgorithmName]::SHA256
    $pss = [RSASignaturePadding]::Pss
    $signature = [Convert]::ToBase64String($signer.SignHash([Convert]::FromHexString($hash), $alg, $pss))
    $expires = $now.AddHours(6).ToUnixTimeSeconds()
    $payload = [Text.Encoding]::ASCII.GetBytes("Rei/b8/win-x64/dev/complete/162.0.2/v1|$id|$expires|$($zip.Length)|$hash|$signature")
    $envelope = [Convert]::ToBase64String($payload) + "`n" + [Convert]::ToBase64String($signer.SignData($payload, $alg, $pss))
    [IO.File]::WriteAllText("$dir/manifest", $envelope)
    [IO.File]::WriteAllText("$dir/leaf.pem", $cert.ExportCertificatePem())
    # The test server imports and immediately unlinks this ephemeral TLS key.
    [IO.File]::WriteAllText("$dir/transport.pem", $tls.ExportPkcs8PrivateKeyPem())
} finally {
    $signer.Dispose()
    $tls.Dispose()
}
