# Tor window release criteria

The [b7 Arti experiment](b7-tor-verification.md) is disabled. Offline tests cover the session controller
and profile policy. The build has no Tor daemon, verified supervisor or OS
network isolation provider. A preference must never enable the feature.

The design draws on Brave's [separate profile](https://github.com/brave/brave-core/blob/ae3cd857c10bb0a07832a335217738b8df912dbd/browser/tor/tor_profile_manager.cc)
and [navigation checks](https://github.com/brave/brave-core/blob/ae3cd857c10bb0a07832a335217738b8df912dbd/components/tor/tor_navigation_throttle.cc).
Rei needs its own implementation for Gecko. The [Tor Project](https://support.torproject.org/tor-browser/security/using-tor-with-other-browsers/)
warns that proxy routing alone leaves a browser distinguishable.

Before enabling the menu, require these checks in a controlled environment.

1. Verify the packaged client, its update chain and licenses. Authenticate
   the control channel and bind the listener to one disposable session.
2. Start a separate Rei process and fresh private profile inside an OS network
   boundary allowing only the session's listener. Test direct IPv4 and IPv6,
   DNS, DoH, QUIC, WebRTC, LAN and unrelated loopback destinations.
   Restrictions must apply before startup and through process exit.
3. Check network traces for startup, redirects, workers, service requests,
   downloads, certificate checks and recovery. Simulate bootstrap failure,
   a disconnected circuit and a daemon crash. No direct retry or opening
   in a normal window is acceptable.
4. Check simultaneous normal, private and Tor windows with distinct cookies,
   credentials, site data and session restore. Test cleanup after crashes.
5. Review fingerprinting exposure, site circuit isolation and external protocol
   prompts. Mark the window clearly and explain limits before navigation.
6. Record tested versions, platform, evidence and remaining limitations.
   Simulated lifecycle tests cannot clear these gates.
