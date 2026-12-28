# Workspaces in b7

## What changes

Rei keeps Gecko's tabs, session history, containers and workspace model. Inactive workspaces now drop the selected-tab IntersectionObserver, pending hover timer and associated listeners. A later refinement skips construction while the strip fits. The scrollbox's existing overflow and underflow events own that transition. Stale observer callbacks check the signal and watched tab. This is partial UI virtualization. Workspace containers and tab elements still exist, and visiting a space can create observers.

Ordinary concurrent switch requests recheck their ticket after the previous animation completes. The newest ordinary request wins. Required initializations still run. Reuse unchanged indicator labels and icons, avoid repeated position searches and check the active space before applying a delayed theme. Existing window synchronization and Gecko session restoration remain authoritative.

## Controls

![Native workspace exceptions in a disposable profile](b7-images/workspace.png)

In Settings > Performance, select a workspace and choose the global rule, keep active or a custom interval between five minutes and seven days. A zero value protects the space. Removing an override restores the default. Preferences follow the workspace identifier, so renaming a workspace does not lose its rule. Workspace names and tab URLs are not copied into that preference.

The workspace menu can protect the space, return to it or request restoration of all its pending tabs. Returning selects one tab first. Explicit restore requests use Gecko's native insertion and activation path, yielding between batches. The settings summary counts pending tabs without constructing their linked browsers. It omits locked spaces on refresh, and both action paths recheck eligibility.

## Lifecycle

| State | Source of truth |
| --- | --- |
| Active | The window's current workspace |
| Inactive | A different workspace, including one with a mixture of pending and loaded tabs |
| Hibernating | A discard operation currently owns a tab in that workspace |
| Hibernated | Pending tabs exist and no loaded member remains |
| Restoring | A coordinator request or native tab restoration is active |

No separate hibernation database or second scheduler is introduced. Active and protected tabs can keep a workspace partly loaded. The browser validates ownership, window, selection, workspace, lock state and generation across asynchronous work. Reloading an interrupted restore requires a fresh request. A duplicate request cannot overlap the first one. These checks reduce the risk of restoring into the wrong space or discarding a tab moved to another window.

## Remaining limits

Native restore uses an internal SessionStore event also used by split view. Recheck it on Gecko updates. Metadata counts are local to a window. Existing b6 safety checks remain the first line of protection for edits, media, dialogs and other active work. Full restoration of arbitrary page state, crashes during synchronization, session startup with many workspaces and cross-window races need browser-level validation.

[Floorp workspace sync](https://github.com/Floorp-Projects/Floorp/blob/383b47fe0d907e559cf509424dce78be121adee4/browser-features/modules/modules/workspaces/FloorpWorkspacesSync.sys.mts) also filters private windows and avoids duplicate providers. [Sidebery](https://github.com/mbnuqw/sidebery/tree/042f38b7753992114c3c692d5b9f43e7353879fc) handles restoration and discarded state separately. Rei keeps native session ownership instead of maintaining an extension-style copy of tab history.

## Visual verification

Use a new directory and a disposable profile via the capture tool. The optional flag exercises a fully unloaded workspace, selective return and full restoration. It also captures Performance in both color schemes and the actual host About dialog. The original overlay uses a b6 host, so its About dialog cannot verify b7.

    python tools/benchmarks/memory/capture.py EXE OUT --workspaces
