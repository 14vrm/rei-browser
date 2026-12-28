/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

export const MINUTE = 60000;
export const MiB = 1024 ** 2;
export const LEVELS = ["normal", "moderate", "high", "critical", "emergency"];
export const MODES = ["conservative", "balanced", "aggressive", "custom"];
export const PREFIX = "rei.performance.";
export const DEFAULTS = Object.freeze({
  "memorySaver.enabled": true,
  "memorySaver.mode": "balanced",
  "memorySaver.inactivityTimeout": 30,
  "memorySaver.protectPinned": true,
  "memorySaver.protectEssentials": true,
  "memorySaver.protectMedia": true,
  "memorySaver.showIndicators": true,
  "memorySaver.exceptions": "",
  "workspaceHibernation.enabled": true,
  "workspaceHibernation.overrides": "{}",
  "workspaceHibernation.timeout": 20,
});

// All inputs are bytes. Do not interpret an unavailable sample as zero.
export function pressure({ total, available, commitFree, signal = 0 }, previous = 0) {
  const scale = Math.max(0.5, Math.min(2, (total || 8192 * MiB) / (8192 * MiB)));
  const ram = Number.isFinite(available) && available >= 0 ? available / MiB : Infinity;
  const commit = Number.isFinite(commitFree) && commitFree >= 0 ? commitFree / MiB : Infinity;
  let level = signal;
  for (const [i, limit] of [3072, 2048, 1024, 512].entries()) {
    const margin = previous > i ? 1.15 : 1;
    if (ram < limit * scale * margin || commit < limit * margin) {
      level = Math.max(level, i + 1);
    }
  }
  return level;
}

export function normalizeHost(input) {
  try {
    const url = new URL(input.includes("://") ? input : "https://" + input);
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password ||
        url.pathname !== "/" || url.search || url.hash || url.port) {
      return "";
    }
    return url.hostname.toLowerCase().replace(/\.$/, "");
  } catch {
    return "";
  }
}

export function excepted(host, sites) {
  host = host.toLowerCase().replace(/\.$/, "");
  return sites.some(site => host === site || host.endsWith("." + site));
}

export function timeout(policy, level, away) {
  const custom = policy.mode === "custom";
  const minutes = custom ? policy.inactivityTimeout :
    { conservative: 120, balanced: 45, aggressive: 15 }[policy.mode] ?? 45;
  const base = away && policy.hibernate ? policy.workspaceTimeout : minutes;
  const limit = Math.min(10080, Math.max(5, base));
  // Explicit custom deadlines are kept except under serious pressure.
  const multiplier = custom ? 1 : [1, 0.8, 0.5, 0.25, 0.1][level];
  return MINUTE * Math.max(1, Math.min(limit * multiplier, [Infinity, Infinity, 15, 5, 1][level]));
}

export function importance(item) {
  // Larger numbers go first. An isolated process gets one bonus, while
  // shared tabs divide the process estimate among all of its owners.
  return Math.min(1440, item.age / MINUTE) + (item.away ? 600 : 0) +
    Math.min(240, item.bytes / MiB) + (item.exclusive ? 80 : 0) -
    Math.min(item.visits, 10) * 45 - Math.min(5, item.restores) * 90 -
    (item.pinned ? 4000 : 0);
}

export function grace(restores) {
  return Math.min(120, 5 * 2 ** Math.min(5, restores - 1)) * MINUTE;
}

export function protectedTab(t, p) {
  return !!(t.selected || t.visible || t.split || t.glance || t.private ||
    t.pending || t.busy || t.closed || t.unsafe || t.sharing || t.pip ||
    t.dialog || t.undiscardable || t.playing || t.printing || t.editing ||
    t.upload || t.restoring || t.kept || t.exception ||
    (t.pinned && !t.essential && p.protectPinned) ||
    (t.essential && p.protectEssentials) || (t.media && p.protectMedia));
}
