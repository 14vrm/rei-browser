# Isolated Windows x64 verification

Use a reviewed checkout of main. The supported experiment is per user, unpacked and development-only. Never point the harness at an installed browser, an existing profile or unreviewed binaries. A signed update from a test signer is still a test build.

## Acquire fresh packages

```powershell
gh workflow run b8-candidate.yml --ref main
gh run watch $run --exit-status
$lab = "$env:LOCALAPPDATA/ReiMARLab/run-$run"
gh run download $run --pattern 'rei-b8-win64-mar-*' --dir "$lab/packages"
gh attestation verify "$lab/packages/rei-b8-win64-mar-target/unsigned.mar" --repo 14vrm/rei-browser --signer-workflow 14vrm/rei-browser/.github/workflows/b8-candidate.yml
```

Record the run number, revision, workflow file and SHA-256 of every input. Verify provenance for both browser archives, the unsigned MAR and signmar.exe. Review the trusted checkout before executing build products. Downloading an artifact alone supplies no publisher trust.

## Isolated signing machine

The lab expects a password-protected NSS SQL database in LocalAppData/ReiMARLab/keys/mardb with the primary test certificate nickname Rei MAR lab. The local secret.dpapi is a SecureString exported for the current Windows user only. The RSA-PSS signer uses metadata.dpapi, an independent DPAPI-protected PKCS#8 key matching the checked-in public metadata.spki. No private key or database belongs in the repository. These keys cannot be recreated from a checkout.

For a fresh lab generate new development credentials outside the checkout. In a private directory use the following for each test slot, substituting secondary for primary on the second pass. Use interactive passphrases. Use Mozilla NSS certutil rather than the Windows utility with the same name.

```sh
openssl req -new -x509 -newkey rsa:4096 -sha384 -days 14 -keyout primary.key -out primary.pem -subj "/CN=Rei disposable primary"
openssl pkcs12 -export -name "Rei MAR lab" -inkey primary.key -in primary.pem -out primary.p12
mkdir mardb
certutil -N -d sql:mardb
pk12util -i primary.p12 -d sql:mardb
```

Create the separate development target signer in a **new** keys directory in PowerShell 7. Never overwrite the active lab.

```powershell
if (Test-Path ./metadata.dpapi) { throw 'Use an empty private directory' }
Read-Host 'NSS lab password' -AsSecureString | ConvertFrom-SecureString | Set-Content secret.dpapi
$rsa = [Security.Cryptography.RSA]::Create(3072)
try {
  [IO.File]::WriteAllBytes("$pwd/metadata.dpapi",[Security.Cryptography.ProtectedData]::Protect($rsa.ExportPkcs8PrivateKey(),$null,'CurrentUser'))
  [Convert]::ToBase64String($rsa.ExportSubjectPublicKeyInfo()) | Set-Content -Encoding ascii metadata.spki
} finally { $rsa.Dispose() }
```

Before the Actions build, update only the three public files in tools/native-mar after explicit review. Key changes require fresh binaries. A metadata-only rotation cannot make an old updater accept a different MAR signer.

## Run acceptance checks

Install psutil for Python 3.11+ in an isolated environment. Place the exact signed AMO British English Dictionary 4.0.9 and Offline QR Code Generator 1.9 packages under addons as dictionary.xpi and extension.xpi. The fixture checks their SHA-256 before installation. For migration place an extracted verified b7 folder at b7/rei inside the lab. All paths below are relative to the checkout.

```powershell
./tools/native-mar/sign-lab.ps1 -Lab $lab
foreach ($case in 'good','timer','ui','uierror','bad','digest','stale','offline','endpoint','truncated','interrupt','multi','workspace','migration') {
  ./tools/native-mar/test.ps1 -Lab $lab -Case $case
}
```

The driver creates a new test profile and installation per case. The local HTTPS server lives only during a test and listens on 127.0.0.1 port 48973. A fresh CA is trusted in the disposable profile. The private TLS PEM is removed immediately after loading. Every run records before and after JSON, chrome screenshots, browser events and native logs. Treat even disposable logs as private. Timer mode backdates the check preference. UI mode clicks the actual controls. The driver normally requests a graceful quit and opens the same profile again. Multi keeps a second window open through staging and closes it before restart.

The bad case flips one signature bit and re-signs the metadata over the changed bytes. Require native error 19. Digest mode changes the bytes without updating the metadata and must fail before staging. Stale mode changes the signed payload. The endpoint case returns HTTP 503 once and explicitly retries. Offline simulates unavailability with HTTP 503. Interrupt requires a Range resume at 1 MiB. A successful process launch alone never establishes an upgrade. Compare the live ID, profile fields and every packaged file.
