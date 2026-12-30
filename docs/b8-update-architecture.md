# b8 update architecture

Only the opt-in Windows x64 reimar pair trusts the disposable lab keys. It requires a writable user-owned install, a regular browser window and a disposable profile with the loopback CA. There is no public endpoint. The ordinary installer retains the signed installer check. b7 cannot bootstrap this channel from the public repository by itself.

```mermaid
flowchart LR
  Pin[Firefox SHA-512 lock] --> Import[Surfer import and overlay checks]
  Import --> Actions[ThinLTO platform builds]
  Actions --> Inventory[Checksums and input SBOM]
  Inventory --> Proof[Isolated provenance job]
  Actions --> Signer[Reviewed Windows complete MAR]
  Signer --> NSS[Offline NSS signer]
  NSS --> Metadata[Separate metadata signer]
  Metadata --> HTTPS[Loopback HTTPS]
  HTTPS --> Check[Gecko checker]
  Check --> Verify[Envelope and target constraints]
  Verify --> Fetch[Resumable Gecko download]
  Fetch --> Digest[Size and SHA-512]
  Digest --> Stage[Native signature check and staging]
  Stage --> Restart[Requested restart and installation]
  Restart --> VerifyBoot[Check live identity and profile]
  Verify -->|Rejected| Keep[Keep existing install]
  Digest -->|Mismatch| Keep
  Stage -->|Rejected| Keep
```

## Boundaries

- The opt-in build script applies the checker change to the imported source before compiling. Every replacement requires one matching source location. The product remains 1.28b8, display b8, Firefox 162.0.2. The pair uses the commit timestamp in UTC and the following second. Rebuilding the same commit does not advance the pair. Allocate unique monotonically increasing IDs before any distribution.
- The fixed URL ends in update.xml for Gecko compatibility. The response is JSON. Verify the exact UTF-8 payload with RSA-PSS and SHA-256, 32-byte salt. Allow only the Windows x64 target, Rei identity, reimar, complete format, b8, fourteen-digit nondecreasing build ID, signed byte count at most 512 MiB, SHA-512 and a validity interval of at most one day. An equal ID produces an empty list. No response can select a new artifact URL.
- Convert accepted fields to a small internal XML document. The platform downloader performs its normal size check, then compares the signed digest off the main thread. The native updater separately verifies the MAR against its embedded certificates and channel. Staging and restart use Firefox ownership, locks, recovery and history.
- General and About share one foreground AppUpdater. Explicit checks request confirmation before download. The installation setting applies to background checks. Do not start a second check when registering the hidden Firefox About preference model. Closing the view does not force a restart. The restart command notifies cancellation observers and requests an attempted quit.
- Gecko retains its timer, update listeners and retry behavior. No new service or polling thread is installed. A private-only or offline context exits before the lab checker opens a connection. Mixed-window routing and notification behavior in fullscreen still need review.
- Linux managed packages retain their package-manager policies. AppImage replacement remains manual. macOS needs platform validation before any native self-update channel can be considered.

## Constraints

No partial archives, public keys for production updates, live endpoint, auto-publication or maintenance service are enabled by this experiment. Metadata expiry is checked at discovery. Persisted pending updates rely on Gecko's native signature and installation checks. Revalidate freshness at activation and add persistent rollback counters before exposing a network endpoint. A failed download is not authority to install an old version. Never delete or reset a profile to recover an update.
