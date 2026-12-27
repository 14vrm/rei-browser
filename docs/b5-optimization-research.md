# b5 design review

Revisions below identify inspected files. These are engineering judgments, not measured speedups. No external implementation was imported. File-level notices govern individual sources.

## yokoffing/Betterfox

[067172a4b0dc90e78e5b8b94d9abfe6430c6a7be](https://github.com/yokoffing/Betterfox/tree/067172a4b0dc90e78e5b8b94d9abfe6430c6a7be) · MIT

[Fastfox.js](https://github.com/yokoffing/Betterfox/blob/067172a4b0dc90e78e5b8b94d9abfe6430c6a7be/Fastfox.js)

Fastfox increases some graphics caches to trade RAM for throughput. Reject blanket cache sizing. Gecko manages its surfaces and this host has limited memory.

## oxc-project/oxc

[a04b1cdf1bb04a6e20924ddcb9d078e7f89bf71d](https://github.com/oxc-project/oxc/tree/a04b1cdf1bb04a6e20924ddcb9d078e7f89bf71d) · MIT

[crates/oxc_allocator/src/lib.rs](https://github.com/oxc-project/oxc/blob/a04b1cdf1bb04a6e20924ddcb9d078e7f89bf71d/crates/oxc_allocator/src/lib.rs), [crates/oxc_ast/src/ast/js.rs](https://github.com/oxc-project/oxc/blob/a04b1cdf1bb04a6e20924ddcb9d078e7f89bf71d/crates/oxc_ast/src/ast/js.rs)

Oxc allocates short-lived AST nodes together in bump arenas. Gecko already has parser lifetimes. Apply the lifetime principle to preview resources by releasing the bitmap when drawing ends. No arena integration because DOM resources require prompt disposal.

## bytecodealliance/wasmtime

[2984ebe33cde25d67ea118063785fd101690c13b](https://github.com/bytecodealliance/wasmtime/tree/2984ebe33cde25d67ea118063785fd101690c13b) · Apache-2.0

[cranelift/codegen/src/context.rs](https://github.com/bytecodealliance/wasmtime/blob/2984ebe33cde25d67ea118063785fd101690c13b/cranelift/codegen/src/context.rs), [cranelift/codegen/src/ir/dfg.rs](https://github.com/bytecodealliance/wasmtime/blob/2984ebe33cde25d67ea118063785fd101690c13b/cranelift/codegen/src/ir/dfg.rs)

Cranelift retains compilation buffers in a reusable Context and uses indexed IR. Warp and Baseline already manage compilation state. Defer mid-tier work until profiling shows compiler pressure. Pooling can retain peak capacity.

## swc-project/swc

[4b196d8720454da249b64b45d1ae7f9e11d86f5c](https://github.com/swc-project/swc/tree/4b196d8720454da249b64b45d1ae7f9e11d86f5c) · Apache-2.0

[crates/swc_atoms/src/lib.rs](https://github.com/swc-project/swc/blob/4b196d8720454da249b64b45d1ae7f9e11d86f5c/crates/swc_atoms/src/lib.rs), [crates/swc_ecma_parser/src/lib.rs](https://github.com/swc-project/swc/blob/4b196d8720454da249b64b45d1ae7f9e11d86f5c/crates/swc_ecma_parser/src/lib.rs), [crates/swc_ecma_ast/src/expr.rs](https://github.com/swc-project/swc/blob/4b196d8720454da249b64b45d1ae7f9e11d86f5c/crates/swc_ecma_ast/src/expr.rs)

SWC uses atoms in boxed expression trees. Gecko has atoms. Avoid a persistent chrome interning table because it could pin arbitrary URLs. Reuse the constant blank URI only.

## trynova/nova

[726b174175abf2382c3d119fa768057553e69fab](https://github.com/trynova/nova/tree/726b174175abf2382c3d119fa768057553e69fab) · MPL-2.0

[nova_vm/src/ecmascript/types/language/value.rs](https://github.com/trynova/nova/blob/726b174175abf2382c3d119fa768057553e69fab/nova_vm/src/ecmascript/types/language/value.rs)

Nova separates typed heap vectors from compact handles and inline primitives. SpiderMonkey owns JS values and moving GC. Avoid duplicating active workspace arrays in chrome instead. A value layout change risks GC barriers and ABI compatibility.

## boa-dev/boa

[79acc955149b8c16f6beb6cee9b3dc21a3dac2cf](https://github.com/boa-dev/boa/tree/79acc955149b8c16f6beb6cee9b3dc21a3dac2cf) · MIT per GitHub metadata

[core/gc/src/lib.rs](https://github.com/boa-dev/boa/blob/79acc955149b8c16f6beb6cee9b3dc21a3dac2cf/core/gc/src/lib.rs), [core/string/src/lib.rs](https://github.com/boa-dev/boa/blob/79acc955149b8c16f6beb6cee9b3dc21a3dac2cf/core/string/src/lib.rs), [core/engine/src/vm/code_block.rs](https://github.com/boa-dev/boa/blob/79acc955149b8c16f6beb6cee9b3dc21a3dac2cf/core/engine/src/vm/code_block.rs)

Boa uses traced bytecode objects with inline caches and shared Latin-1/UTF-16 strings. SpiderMonkey already supports compact strings and traced scripts. Defer alternate representations pending allocation profiles. A second heap would complicate tracing.

## mozilla-firefox/firefox

[240969af5975604545e2a230c17bcb3868808f45](https://github.com/mozilla-firefox/firefox/tree/240969af5975604545e2a230c17bcb3868808f45) · MPL-2.0 for reviewed Gecko sources

[browser/components/tabbrowser/TabUnloader.sys.mjs](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/browser/components/tabbrowser/TabUnloader.sys.mjs), [dom/media/webaudio/AudioBuffer.cpp](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/dom/media/webaudio/AudioBuffer.cpp), [netwerk/dns/nsHostResolver.cpp](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/netwerk/dns/nsHostResolver.cpp), [toolkit/components/resistfingerprinting/RFPTargets.inc](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/toolkit/components/resistfingerprinting/RFPTargets.inc), [toolkit/components/resistfingerprinting/RFPTargetsDefault.inc](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/toolkit/components/resistfingerprinting/RFPTargetsDefault.inc), [testing/awsy/awsy/test_memory_usage.py](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/testing/awsy/awsy/test_memory_usage.py)

AWSY samples startup, loaded and closed tabs. Adopt phased measurements without forced collections. TabUnloader excludes selected tabs. Keep native pressure decisions, Fission and the Rei active-view guard. Use native FPP targets and TRR-only handling for strict mode. Do not amplify eviction or remove fallback globally.

## chromium/chromium

[98bcaebf3f9fe91b39c6a01bde6172bfac24256d](https://github.com/chromium/chromium/tree/98bcaebf3f9fe91b39c6a01bde6172bfac24256d) · BSD-3-Clause

[chrome/browser/resource_coordinator/tab_lifecycle_unit.cc](https://github.com/chromium/chromium/blob/98bcaebf3f9fe91b39c6a01bde6172bfac24256d/chrome/browser/resource_coordinator/tab_lifecycle_unit.cc)

Chromium tracks lifecycle and discard eligibility. Gecko already supports pressure unloading. Defer proactive suspension to avoid lost state and misleading RAM gains.

## brave/brave-core

[ae3cd857c10bb0a07832a335217738b8df912dbd](https://github.com/brave/brave-core/tree/ae3cd857c10bb0a07832a335217738b8df912dbd) · MPL-2.0

[chromium_src/third_party/blink/renderer/modules/webaudio/audio_buffer.cc](https://github.com/brave/brave-core/blob/ae3cd857c10bb0a07832a335217738b8df912dbd/chromium_src/third_party/blink/renderer/modules/webaudio/audio_buffer.cc)

Brave applies site/session keyed audio farbling. Gecko supports latency and channel normalization. Avoid injecting noise into audio buffers because editing and playback fidelity matter. Gecko readback remains a separate gap.

## WebKit/WebKit

[974090169d8ed5d25d24c8e61251b3019b434ad5](https://github.com/WebKit/WebKit/tree/974090169d8ed5d25d24c8e61251b3019b434ad5) · LGPL-2.0-or-later for MemoryCache.cpp

[Source/WebCore/loader/cache/MemoryCache.cpp](https://github.com/WebKit/WebKit/blob/974090169d8ed5d25d24c8e61251b3019b434ad5/Source/WebCore/loader/cache/MemoryCache.cpp)

WebCore prunes decoded resources with hysteresis. Gecko already has an image cache. Release obsolete window previews at ownership boundaries instead of shrinking all image caches. Early eviction increases decode costs.

## arkenfox/user.js

[06914fb7d2d4904f078995005b65745ec9861bfc](https://github.com/arkenfox/user.js/tree/06914fb7d2d4904f078995005b65745ec9861bfc) · MIT

[user.js](https://github.com/arkenfox/user.js/blob/06914fb7d2d4904f078995005b65745ec9861bfc/user.js)

Arkenfox distinguishes FPP from broad RFP. Use the existing optional RFP control for UTC and stronger normalization. Forced locale changes can break calendars and accessibility.

## privacytests/privacytests

[63508f7869d5e7da902e356a8b664405a900eab8](https://github.com/privacytests/privacytests/tree/63508f7869d5e7da902e356a8b664405a900eab8) · MIT

[scripts/test.js](https://github.com/privacytests/privacytests/blob/63508f7869d5e7da902e356a8b664405a900eab8/scripts/test.js), [scripts/dns-test.js](https://github.com/privacytests/privacytests/blob/63508f7869d5e7da902e356a8b664405a900eab8/scripts/dns-test.js), [static/deviceFingerprinting.js](https://github.com/privacytests/privacytests/blob/63508f7869d5e7da902e356a8b664405a900eab8/static/deviceFingerprinting.js)

The suite compares multiple devices and watches DNS on the network. Reuse pinned probes and controls. Browser logs and synthetic cookies cannot substitute for all published tests.

## Floorp-Projects/Floorp

[6340916c75d096d512bff384e365dc098a3b5963](https://github.com/Floorp-Projects/Floorp/tree/6340916c75d096d512bff384e365dc098a3b5963) · MPL-2.0

[browser-features/chrome/common/workspaces/data/config.ts](https://github.com/Floorp-Projects/Floorp/blob/6340916c75d096d512bff384e365dc098a3b5963/browser-features/chrome/common/workspaces/data/config.ts), [browser-features/chrome/common/workspaces/index.ts](https://github.com/Floorp-Projects/Floorp/blob/6340916c75d096d512bff384e365dc098a3b5963/browser-features/chrome/common/workspaces/index.ts)

Floorp separates workspace configuration from UI. Keep the Rei workspace cache, preserve ordering and avoid sorting a copy on each cache miss. Replacing workspace persistence would risk session compatibility.

## wolf

[6e8d90321d134a2eb2f89657557549a4253d926c · settings/librewolf.cfg](https://codeberg.org/librewolf/source/src/commit/6e8d90321d134a2eb2f89657557549a4253d926c/settings/librewolf.cfg) · MPL-2.0 Gecko profile sources

LibreWolf enables RFP and partitioning. Retain first-party storage and site exceptions. Avoid sweeping logout and forced timezone changes.

## mullvad

[679c629c082aeb0a8481b69fd4ee98336bea49b9 · browser/app/profile/001-base-profile.js](https://gitlab.torproject.org/tpo/applications/mullvad-browser/-/blob/679c629c082aeb0a8481b69fd4ee98336bea49b9/browser/app/profile/001-base-profile.js) · MPL-2.0 Gecko profile sources

Mullvad Browser standardizes fingerprinting and limits persistent state. Keep stronger normalization optional to preserve scheduling. Do not force memory-only permissions across ordinary profiles.

## tor

[45fd9a0bce34972aaf5d3e7b11462bedcf76e7d6 · browser/app/profile/001-base-profile.js](https://gitlab.torproject.org/tpo/applications/tor-browser/-/blob/45fd9a0bce34972aaf5d3e7b11462bedcf76e7d6/browser/app/profile/001-base-profile.js) · MPL-2.0 Gecko profile sources

Tor Browser restricts third-party cookies and standardizes many surfaces. Keep the isolated experiment gated. Cookie restrictions alone cannot provide network isolation.

## Further evidence

Zen [issue 17460](https://github.com/zen-browser/desktop/issues/17460) and [013f2fa](https://github.com/zen-browser/desktop/commit/013f2fa37ae64497ae28c2fd13145001730054aa) cover deselection before capture. b4 already has this guard. The asynchronous decode race and rejected promise are separate cases. Preserve the selected placeholder document. Reusing a docshell across windows risks sharing history, principals or browsing contexts. [Issue 12922](https://github.com/zen-browser/desktop/issues/12922) illustrates why unload checks matter.

See [Hunting Leaks](https://firefox-source-docs.mozilla.org/xpcom/huntingleaks.html), [DNS resolver design](https://firefox-source-docs.mozilla.org/networking/dns/dns-over-https-trr.html) and [Brave fingerprinting defenses](https://brave.com/privacy-updates/4-fingerprinting-defenses-2.0/). The Mozilla wiki blocked direct [MemShrink](https://wiki.mozilla.org/Performance/MemShrink) and [Fission](https://wiki.mozilla.org/Project_Fission/Memory) access. The AWSY documentation link was unavailable, so the pinned AWSY implementation was used. Deferred items include DMD, heap attribution and process overhead experiments.

## Gecko allocation paths and compiler decision

All Gecko paths in this section refer to [Firefox 162.0.2 at 240969af](https://github.com/mozilla-firefox/firefox/tree/240969af5975604545e2a230c17bcb3868808f45). Changes use existing source overlays under the original MPL 2.0 terms.

| Path | Decision | Constraint |
|---|---|---|
| SessionStoreUtils.cpp | Reserve space for known origin and entry counts before appending | Retain separate principal checks and per-origin storage |
| SessionStore.sys.mjs | Count closed tabs and grouped tabs directly | Keep sorting and restoration indices for callers that request the actual list |
| TabUnloader.sys.mjs | Skip unrelated process IDs while collecting tab costs | Leave memory-pressure handling, unload order and browser process limits intact |
| UrlClassifierRemoteSettingsService.sys.mjs | Convert downloaded bytes in bounded 8 KiB batches | Preserve binary values, verification and all-or-nothing update behavior |
| BrowserWindowTracker.sys.mjs | Identify a generated blank homepage for an existing synced window | Keep user arguments, real homepages, private windows and adopted tabs out of this path |
| Settings and workspaces | Initialize sections on demand, share refresh work and skip inactive workspace sorting | Initialize search dependencies on first use and keep observers scoped to their owner |

### SpiderMonkey

The [JIT options](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/js/src/jit/JitOptions.cpp), [JitScript lifetime](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/js/src/jit/JitScript.cpp) and [Ion compilation path](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/js/src/jit/Ion.cpp) have different costs. Lowering a warmup threshold could increase code memory and compilation work on short-lived sites. Delaying optimization could increase interaction latency. A small change in total browser memory cannot identify either effect.

The [dashboard probe](../tools/benchmarks/memory/jit.py) checks a deterministic calculation, updates a DOM list and samples frame intervals, then navigates away. It requests anonymized [Gecko memory reporter](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/js/xpconnect/src/XPCJSRuntime.cpp) totals before and after. Buckets can include the browser UI and unrelated runtime activity. Small paths may be aggregated. Timers have limited precision. Use native compilation profiles, bailout counts, code survival across GC and representative site traces before proposing any compiler change. No new JIT tier, warmup tuning, GC threshold or dependency was introduced.

## Follow-up source review

[MemShrink](https://wiki.mozilla.org/Performance/MemShrink) and [Fission memory](https://wiki.mozilla.org/Project_Fission/Memory) motivate separate parent, content, graphics and heap reporting. The main libraries here share neither an allocator nor a single ownership model. The [PartitionAlloc design](https://chromium.googlesource.com/chromium/src/+/main/base/allocator/partition_allocator/PartitionAlloc.md) also distinguishes reserved address space from committed storage. The comparison below covers selected source changes, not a complete upstream backport audit.

| Source change | Decision for b5 |
|---|---|
| [mozilla-firefox 426fea0d8](https://github.com/mozilla-firefox/firefox/commit/426fea0d8599c1867e30c1fc1da89b1a443f2f9a) | Loading wallpapers from the library directly avoids keeping an extra representation. The corresponding measured duplicate work here was escaping and copying record text. Gecko already supplies the native JSON writer. |
| [trynova 53f1720f3](https://github.com/trynova/nova/commit/53f1720f34d99468c1f85428c9afef12b2b89d68) | A suspended VM keeps only state needed to resume. Restore events need the live target only until window unload or the measurement deadline. |
| [oxc-project 53675d779](https://github.com/oxc-project/oxc/commit/53675d77979085040b5ec42546ee9d3dbb58b723) | Used ranges separate live arena bytes from capacity. The worker already owns its structured clone. A write index compacts that storage without allocating a second result vector. A region allocator cannot replace tracing for live JS objects. |
| [swc-project 84e9cc531](https://github.com/swc-project/swc/commit/84e9cc531ed6ee33ebb6bad2b7881549ce9aadd5) | The lexer avoids cloning its buffer when building atoms. Use the existing native writer on printable ASCII and keep the full escaping implementation for the rest. No interning pool for user or remote strings. |
| [boa-dev 70a6df297](https://github.com/boa-dev/boa/commit/70a6df29729f8b98fc303baebdb4a5676fdfd839) | Releasing the AST after execution and using compact vectors in code blocks are useful lifetime precedents. Gecko already recycles parser storage. A retained document is not evidence of an AST leak. |
| [bytecodealliance 3a14fa398](https://github.com/bytecodealliance/wasmtime/commit/3a14fa398ef0952d4d99ecba5d1ed4a579b9e4b7) | Preorder links in the dominator tree avoid a second representation. No corresponding duplicate SpiderMonkey structure was demonstrated by the code-size counters. |
| [chromium e10abf701](https://github.com/chromium/chromium/commit/e10abf7013ae5ea8f04b50dc6519bb8a78fe409b) | Vulkan allocation callbacks account for graphics storage separately. Use per-process Windows GPU counters separately from private commit. PartitionAlloc reclamation and tab discard are not portable fixes for live SWGL surfaces. |
| [WebKit 2bea83cfe](https://github.com/WebKit/WebKit/commit/2bea83cfe53c0b1a8b7a826449b38fb659085942) | Separate match-pattern storage and explicit MemoryCache pruning address different owners. Avoid global cache reductions while images belong to live documents. |
| [brave 8cad1b5de](https://github.com/brave/brave-core/commit/8cad1b5de6c028eb28f2ae63b9cb10c73d7ef6d1) | The sequential checker resets its update context on completion. The session-store experiment similarly links cleanup to both completion and the owner going away. |
| [Floorp-Projects 8b4914481](https://github.com/Floorp-Projects/Floorp/commit/8b4914481b186f2bbe24350434035ce2ac1cdff4) | The input-stream change limits pending work and uses async readiness. Existing tracking list processing already bounds concurrent work. No new idle reclamation timer. |
| [yokoffing dfce923d8](https://github.com/yokoffing/Betterfox/commit/dfce923d85e0c39ead5c456521ddd511370a5491) | The media cache preference changes a global budget. The 50-tab parent spike occurs with no playing media. Leave buffering alone. |
| [zen-browser 7ed7b63b0](https://github.com/zen-browser/desktop/commit/7ed7b63b084b453d2b90230da09002f3bc642292) | The Glance preview path avoids a base64 copy and requires URL cleanup. Prior b5 work already covers preview resource ownership. No second implementation. |
