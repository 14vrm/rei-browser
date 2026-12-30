# MPL-2.0. Isolated Windows lab only. Requires PowerShell 7.
param([Parameter(Mandatory)][string]$Mar, [Parameter(Mandatory)][ValidatePattern('^[0-9]{14}$')][string]$Build,
      [string]$Directory = "$env:LOCALAPPDATA/ReiMARLab/keys")
$ErrorActionPreference = 'Stop'
$rsa = [Security.Cryptography.RSA]::Create()
try {
    $secret = [Security.Cryptography.ProtectedData]::Unprotect(
        [IO.File]::ReadAllBytes((Join-Path $Directory metadata.dpapi)), $null, 'CurrentUser')
    $rsa.ImportPkcs8PrivateKey($secret, [ref]$null)
    if ([Convert]::ToBase64String($rsa.ExportSubjectPublicKeyInfo()) -cne
        (Get-Content "$PSScriptRoot/metadata.spki" -Raw).Trim()) { throw 'Wrong development signer' }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
    $payload = [ordered]@{
        schema=1; product='rei'; target='WINNT_x86_64-msvc-x64'; channel='reimar'
        format='complete'; version='1.28b8'; build=$Build; issued=$now; expires=$now+86400000
        bytes=(Get-Item -LiteralPath $Mar).Length
        sha512=(Get-FileHash -LiteralPath $Mar -Algorithm SHA512).Hash.ToLowerInvariant()
    } | ConvertTo-Json -Compress
    $signature = $rsa.SignData([Text.Encoding]::UTF8.GetBytes($payload), 'SHA256',
        [Security.Cryptography.RSASignaturePadding]::Pss)
    @{payload=$payload; signature=[Convert]::ToBase64String($signature)} | ConvertTo-Json -Compress
} finally {
    if ($secret) { [Array]::Clear($secret) }
    $rsa.Dispose()
}
