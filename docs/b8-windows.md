# Rei b8 phase 1 · Windows x64 local update proof

On 29 December 2026 the per-user test application updated from 20261229161849 to 20261229161850. Both reported 1.28b8 internally and b8 in the UI. Firefox stayed at 162.0.2, platform build 20261229135323. The [trace](b8-windows/trace.json) records UTC events, origin requests, browser process IDs and the common fixture values across eight live captures. The final two counts in the PASS line are the old and clean new installation file counts.

## What was built

The lab compiles two different x64 .NET Framework application hosts with the Windows C# compiler. Each host starts the real compiled Rei browser with its packaged browser/application.ini via -app, a fixed disposable profile and a lab-only chrome status bar. Each complete ZIP includes the host, application resources, browser and Gecko libraries. Browser identity was read from Services.appinfo and AppConstants in running processes. The b7 Little Window module matched the committed source and the package checks confirmed the Tor gate stayed off.

The runtime input was [e71c41c Windows ThinLTO](https://github.com/14vrm/rei-browser/actions/runs/52533178593), SHA-256 `9df0617fcfbb662251470ed38c7caf117e4fc97b73f5450997b614a2eedd324e`. The earlier b7 build has a manual signed installer manifest and an inactive updates.rei.invalid URL. Its compiled updater has no provisioned Rei lab MAR trust key. The local checkout lacked a configured Gecko build tree. This experiment kept the existing engine and its updater checks intact. It demonstrates the separate application host path. It does **not** demonstrate Mozilla MAR verification, a fresh Gecko compilation, or updating a normal b7 installation. Shared build settings and CI remain at b7. Only the two test applications carry b8.

| x64 file | SHA-256 |
| --- | --- |
| Old ReiB8.exe | `f3de4bc116690bd2937823c673785d61c4d3f166a63314c12d4de8407f037324` |
| New ReiB8.exe | `190cd5d11a3586d905318b26cf92909186674eae86e3d90e9705b2799687404e` |
| Both rei.exe | `c111716135173ab9d98b3657c3c667b71f4829ad8a82d24607831b36f4004e2c` |
| Both xul.dll | `d826f23692317786192bed3a640b06d81f535a05b79d1423c1b7ec55f7de695b` |

## Trust and activation

[build.ps1](../tools/windows-update/build.ps1) creates an ephemeral 3072-bit RSA signing key in memory. Only the public parameters enter the hosts. RSA-PSS with SHA-256 signs the complete ZIP and separately signs a versioned metadata record binding Rei, b8, Windows x64, dev channel, full package, engine version, target ID, six-hour expiry, length, digest and package signature. Verification uses [Windows RSACng](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.rsacng.verifyhash). There is no Authenticode claim. A separate short-lived, self-signed TLS leaf is pinned by SHA-256 for this loopback endpoint. The host checks hostname and validity, disallows proxies and redirects and uses TLS 1.2. The fixture unlinks its temporary TLS key after loading it. Nothing was installed in the Windows trust store.

[ReiB8.cs](../tools/windows-update/ReiB8.cs) checks once on launch while the browser runs. The old and new builds use the same pinned HTTPS origin. Only a newer verified offer triggers download. The host verifies the length, signature and digest before staging. Normal quit postpones installation and discards the staged ZIP. Restart to update requests a normal browser shutdown. The host waits for clean exit, rechecks expiry, active ID and the locked package, extracts to a new build directory and atomically replaces the current ID file. It then launches the new host. The shared disposable profile stays outside both directories. A per-installation file lock serializes hosts. The test driver observes real processes through loopback Marionette and invokes the browser's restart button. It never replaces the application or selects the new ID itself.

## Observations

| Test | Evidence |
| --- | --- |
| Postpone | Old build discovered, downloaded and staged 214,631,413 bytes automatically. A normal quit kept the old ID. |
| Metadata tamper | Changed signature rejected before a ZIP request. |
| [Package tamper](b8-windows/02-rejected.png) | Flipped one bit at byte offset 107,315,706. Same size, original signed metadata. Package signature rejected. No stage or target directory. All original file hashes matched. |
| [Installation failure](b8-windows/04-recovered.png) | A real Windows handle denied replacement of the current file. The host removed the incomplete target and reopened the earlier build in PID 4344. All original file hashes matched. |
| [Interruption](b8-windows/05-retried.png) | Origin disconnected after 1,048,576 bytes. One retry fetched the whole ZIP from byte zero. Signature and SHA-256 passed. |
| [Restart](b8-windows/06-updated.png) | PID 15408 ran the old build. Installation started at 16:19:57 UTC. PID 11776 ran the new ID and reported Up to date. All 66 relative paths and SHA-256 values matched the clean target. |
| Reopen | PID 11192 ran the new ID. Both new-build checks requested metadata only. |

The complete ZIP hash was `895567af06ae95582d867ea6a58a13588ea50d0e27de7f7b0fd06ba0f8b59983`. The altered copy was `f72d08c93612c57500e8ff673fdd2a9a6f16b573e4927913287aa420e0c60fc1`. A separate PowerShell verification using the compiled host's public parameters accepted the manifest and original ZIP and rejected the altered ZIP.

The eight captures matched on bookmark title and GUID, a separate unvisited archive history entry and visit timestamp, persistent cookie value and expiry, installed and enabled signed Offline QR Code Generator 1.9 and British English Dictionary 4.0.9, two preference values, both workspace names and UUIDs, active workspace, pinned tab and selected ordinary tab. The cookie was set once. The restore preference was enabled. A loopback notes page loaded again on restart. Browser databases naturally change during normal use. No claim of byte-identical profiles, extension-specific vault recovery or unsaved form recovery is made. The existing 57 Node tests passed.

## Reproduction and limits

Use a normal Windows x64 account, .NET Framework 4.8, PowerShell 7.4+, Python 3.11+ with psutil, the exact runtime ZIP and the hash-checked [dictionary](https://addons.mozilla.org/firefox/downloads/file/4996967/british_english_dictionary_2-4.0.9.xpi) and [extension](https://addons.mozilla.org/firefox/downloads/file/4349427/offline_qr_code_generator-1.9.xpi). Run from the checkout.

```powershell
python tools/windows-update/run.py .\rei-b7-win64.zip .\dictionary.xpi .\extension.xpi
```

A new run creates its own %LOCALAPPDATA%\ReiB8Lab\run-… folder. The controller stops the fixture after testing. Keep enough free space for multiple copies of the application. The packages are tied to one test directory and an expiring local origin. Use the runner to generate a fresh pair. Do not distribute these packages. The temporary browser automation flags only apply to test launches.

The early probe exposed an incompatible default TLS negotiation and a cookie fixture that did not persist. The tested pair explicitly uses TLS 1.2 and asserts a one-time Set-Cookie before any update. This proof covers a single user, one window, normal process exits and failure before activation. It leaves crash recovery after activation, power loss, low disk, interrupted extraction, multi-window shutdown, hostile local filesystem changes, long-term key rotation and a permanent launch entry unverified. There is no production service or scheduled agent.

Proposed next step, pending approval, is a Windows-only native [Firefox updater](https://firefox-source-docs.mozilla.org/toolkit/mozapps/update/docs/Implementation.html) evaluation with Rei-specific test MAR trust, independently compiled applications and the same acceptance suite, followed by crash and multi-window tests. No phase 2 work has started.
