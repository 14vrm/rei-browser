#requires -Version 7.2
[CmdletBinding(DefaultParameterSetName="Sign")]
param(
    [Parameter(Mandatory,ParameterSetName="Init")][switch]$Initialize,
    [Parameter(Mandatory,ParameterSetName="Sign")][ValidatePattern('^(b[1-9][0-9]{0,5}|[0-9]+\.[0-9]+\.[0-9]+)$')][string]$Version,
    [Parameter(Mandatory,ParameterSetName="Sign")][string]$Installer
)
$ErrorActionPreference = "Stop"
$keyName = "Rei Browser Windows Release v1"
$publicFile = Join-Path $PSScriptRoot "../src/zen/about/ReiReleaseKey.sys.mjs"
if ($Initialize) {
    if (Test-Path -LiteralPath $publicFile) { throw "A public release key is already pinned." }
    $options = [System.Security.Cryptography.CngKeyCreationParameters]::new()
    $options.KeyUsage = [System.Security.Cryptography.CngKeyUsages]::Signing
    $options.ExportPolicy = [System.Security.Cryptography.CngExportPolicies]::None
    $options.Parameters.Add([System.Security.Cryptography.CngProperty]::new("Length",[BitConverter]::GetBytes([int]3072),0))
    $key = [System.Security.Cryptography.CngKey]::Create([System.Security.Cryptography.CngAlgorithm]::Rsa,$keyName,$options)
} else {
    $key = [System.Security.Cryptography.CngKey]::Open($keyName)
}
$rsa = [System.Security.Cryptography.RSACng]::new($key)
try {
    $public = [Convert]::ToBase64String($rsa.ExportSubjectPublicKeyInfo())
    $module = 'export const RELEASE_KEY = "' + $public + '";'
    if ($Initialize) {
        Set-Content -LiteralPath $publicFile -Value $module -Encoding utf8NoBOM
        Write-Output "Pinned the public key. The private key stays in the Windows user key store."
        return
    }
    if ((Get-Content -Raw -LiteralPath $publicFile).Trim() -cne $module) { throw "Signing key mismatch." }
    $file = Get-Item -LiteralPath $Installer
    if ($file.Name -cne "rei-$Version-setup.exe") { throw "Wrong installer name." }
    $payload = [ordered]@{
        product = "rei-windows-x64"
        version = $Version
        bytes = $file.Length
        sha256 = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    } | ConvertTo-Json -Compress
    $bytes = [Text.Encoding]::UTF8.GetBytes($payload)
    $signature = $rsa.SignData($bytes, [System.Security.Cryptography.HashAlgorithmName]::SHA256, [System.Security.Cryptography.RSASignaturePadding]::Pss)
    $out = Join-Path $file.DirectoryName 'rei-windows.json'
    if (Test-Path -LiteralPath $out) { throw "An existing release manifest would be overwritten." }
    @{payload=$payload;signature=[Convert]::ToBase64String($signature)} | ConvertTo-Json | Set-Content -LiteralPath $out -Encoding utf8NoBOM
    Write-Output $out
} finally {
    $rsa.Dispose()
    $key.Dispose()
}
