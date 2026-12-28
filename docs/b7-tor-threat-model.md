# Protected window threat model for b7

**Disabled on Windows, Linux and macOS.** The normal browser handles the menu request. A separate protected browser would own a disposable profile and one independent Gecko Arti utility. No active session shares an actor or client. Only the utility may eventually reach relays. A utility is not itself a network boundary for the browser.

## Assets and adversaries

Protect origin and DNS destinations, identity, profile data, session unlinkability and ordinary browsing state against malicious sites, trackers, other local applications, accidental browser services and process crashes. A compromised browser, administrator or global traffic observer is outside the promised protection. Do not infer anonymity from Rust, a proxy setting or a running circuit.

## Boundaries

- Ordinary content never supplies a profile, executable, URL, listener or bootstrap command. The separate controller requires a positively verified circuit and a locked network boundary before browser launch. Keep the boundary until the browser tree is dead.
- The diagnostic IPDL actor accepts only an owner number and start/stop. Owner numbers prevent stale operations within that actor. Authentication comes from Gecko's parent endpoint, not a secret number. No navigation, strings or native pointers cross this interface.
- Reject shared launches, unrelated service starts, zero owner, wrong owner, duplicate, busy and post-close requests. One owner per child. Any failure is terminal. Drop the independent keep-alive on exit or rejection. Manual bootstrap remains offline. State 1 means offline, never connected.
- A new directory holds session state and cache. On normal shutdown drop client handles, stop the runtime, then remove the directory and report failure if removal failed. Process death can bypass destructors. A parent-owned restricted directory and crash cleanup are required before network experiments.
- Verify and sign the full Rei package and updater. Verify the compiled dependency graph and notices. Do not use downloadable executable components or inherited Widevine, browser or user credentials as a trust anchor.

## Sandbox review

| Platform | Diagnostic mapping | Missing evidence |
| --- | --- | --- |
| Windows x64 | Existing GenericUtilitySandboxProps. No new registry, file or network grants. | Restricted token, job ownership, broker access, process-tree egress, DNS and abrupt exit tests. |
| Linux x64 | UtilityProcessHost selects the utility broker policy. SetUtilitySandbox selects the utility seccomp policy. | Brokered storage, namespaces, socket family and inherited descriptor restrictions, resolver and network-service containment. |
| macOS ARM64 | Base SandboxPolicyUtility without media or inference additions. | Signed seatbelt policy, entitlements, inherited connections, child services and system resolver behavior. |

Reusing restrictive defaults may prevent state creation or network access. An enabled sandbox preference does not attest enforcement. No rule grants new privileges. If a platform cannot verify a separate policy for both the utility and the protected browser, refuse launch there.
