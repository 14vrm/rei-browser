#requires -Version 7.2
# MPL-2.0. Windows, current user only. Supply copies in an isolated staging directory.
[CmdletBinding(DefaultParameterSetName="Development")]
param(
  [Parameter(Mandatory)][string[]]$Files,
  [Parameter(Mandatory,ParameterSetName="Development")][switch]$Development,
  [Parameter(Mandatory,ParameterSetName="Trusted")][ValidatePattern('^[A-Fa-f0-9]{40}$')][string]$Thumbprint,
  [Parameter(Mandatory,ParameterSetName="Trusted")][uri]$Timestamp,
  [Parameter(Mandatory,ParameterSetName="Trusted")][string]$SignTool
)
$ErrorActionPreference="Stop"
$paths = foreach ($file in $Files) {
  $item = Get-Item -LiteralPath $file
  if ($item.Extension -notin '.exe','.dll' -or (Get-AuthenticodeSignature -LiteralPath $item.FullName).Status -ne 'NotSigned') {
    throw "Supply unsigned PE files only"
  }
  $item.FullName
}
if (!$Development -and ($Timestamp.Scheme -ne 'https' -or !$Timestamp.IsAbsoluteUri)) {
  throw "Use a trusted HTTPS timestamp service"
}
try {
  if ($Development) {
    $rsa = [Security.Cryptography.RSA]::Create(3072)
    $req = [Security.Cryptography.X509Certificates.CertificateRequest]::new(
      'CN=Rei Disposable Test Only', $rsa, 'SHA256', [Security.Cryptography.RSASignaturePadding]::Pkcs1)
    $usage = [Security.Cryptography.OidCollection]::new()
    [void]$usage.Add([Security.Cryptography.Oid]::new('1.3.6.1.5.5.7.3.3'))
    $req.CertificateExtensions.Add([Security.Cryptography.X509Certificates.X509EnhancedKeyUsageExtension]::new($usage,$true))
    $cert = $req.CreateSelfSigned([DateTimeOffset]::UtcNow.AddMinutes(-1),[DateTimeOffset]::UtcNow.AddHours(1))
    $Thumbprint = $cert.Thumbprint
  }
  foreach ($path in $paths) {
    if ($Development) {
      Set-AuthenticodeSignature -LiteralPath $path -Certificate $cert -HashAlgorithm SHA256 | Out-Null
    } else {
      & $SignTool sign /sha1 $Thumbprint /fd SHA256 /tr $Timestamp.AbsoluteUri /td SHA256 $path
      if ($LASTEXITCODE) { throw "SignTool signing failed" }
      & $SignTool verify /pa /tw $path
      if ($LASTEXITCODE) { throw "SignTool verification failed" }
    }
    $result = Get-AuthenticodeSignature -LiteralPath $path
    if ($result.SignerCertificate.Thumbprint -ne $Thumbprint -or
        ($Development -and $result.Status -notin 'UnknownError','NotTrusted') -or
        (!$Development -and ($result.Status -ne 'Valid' -or !$result.TimeStamperCertificate))) {
      throw "Unexpected signature or trust status on $path ($($result.Status))"
    }
    [pscustomobject]@{File=$path; Status=$result.Status.ToString(); Development=[bool]$Development}
  }
} finally {
  if ($cert) { $cert.Dispose() }
  if ($rsa) { $rsa.Dispose() }
}
