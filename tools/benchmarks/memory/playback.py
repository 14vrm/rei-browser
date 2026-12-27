"""Visible, signed-out YouTube measurements with a verified rendition."""
import argparse
import json
import tempfile
import time
from pathlib import Path

from browser import Browser
from gpu import GPU
from live import switch
from run import fixture, sample
from sweep import guard
from youtube import STATE, VIDEOS as HISTORICAL

VIDEOS = {
    **HISTORICAL,
    "earth": ("7fYKMCCPh28", "earth"),
    "zoom": ("U3rPVlsmiqI", "earth"),
}

DETAIL = """
const p = document.querySelector("#movie_player");
const v = p?.querySelector("video");
let stats = {};
try { stats = (p?.wrappedJSObject || p)?.getVideoStats?.() || {}; } catch {}
const codecs = [...document.querySelectorAll('.html5-video-info-panel-content > div')]
    .find(x => /^(codecs|codecuri)/i.test(x.innerText.trim()))?.innerText;
const notice = document.querySelector('ytd-player-error-message-renderer,.ytp-error-content-wrap')?.innerText || '';
const category = /sign in|bot/i.test(notice) ? "interaction" :
  /network|offline|connection/i.test(notice) ? "connection" :
  /unavailable/i.test(notice) ? "unavailable" :
  /error|problem/i.test(notice) ? "player error" : null;
const text = key => typeof stats[key] === "string" ? stats[key].slice(0, 50) :
  typeof stats[key] === "number" ? stats[key] : null;
return {width:innerWidth,height:innerHeight,duration:v?.duration||0,
        quality:text("fmt"),audio:text("afmt"),
        codec:text("vcodec") || codecs?.slice(0,100) || null,
        rate:v?.playbackRate,hidden:document.hidden,
        error:v?.error?.code||null,network:v?.networkState,category};
"""


def select(b, height):
    if not b.js("return !!document.querySelector('.ytp-settings-button')"):
        return False
    b.js("document.querySelector('.ytp-settings-button').click()")
    time.sleep(.6)
    if not b.js("""
      const rows=[...document.querySelectorAll('.ytp-settings-menu .ytp-menuitem')];
      const row=rows.find(x=>/quality|calitate/i.test(x.innerText));
      row?.click();return !!row"""):
        return False
    time.sleep(.6)
    return b.js("""
      const rows=[...document.querySelectorAll('.ytp-quality-menu .ytp-menuitem')];
      const row=rows.find(x=>x.innerText.trim().startsWith(arguments[0]+'p'));
      row?.click();return !!row""", height)


def validate(samples, height):
    """Separate a successful interval from proof of a fixed codec."""
    first, last = samples[0], samples[-1]
    played = last["state"]["time"] - first["state"]["time"]
    frames = last["state"]["frames"] - first["state"]["frames"]
    if played < 120 or last["t"] - first["t"] < 120 or frames <= 0:
        return False
    for sample in samples:
        st, info = sample["state"], sample["info"]
        if (not st.get("expected") or not st.get("title") or st.get("ad")
                or st.get("invalid") or st.get("height") != height
                or info.get("rate") != 1 or info.get("hidden") or info.get("error")):
            return False
    return all(len({s["info"].get(k) for s in samples}) == 1
               for k in ("quality", "audio", "codec", "width", "height"))


def measure(b, gpu, url, clip, height, root, row):
    token, title = VIDEOS[clip]
    b.js("window.resizeTo(1280,840)")
    b.call("Marionette:SetContext", {"value":"content"})
    b.call("WebDriver:SetTimeouts", {"pageLoad":40000, "script":8000})
    for i in range(4):
        b.call("WebDriver:Navigate", {"url":root+str(i)})
        for _ in range(40):
            if b.js("return document.title") == "ready-"+str(i):
                break
            time.sleep(.2)
        else:
            return "background fixture failed"
        switch(b, b.call("WebDriver:NewWindow", {"type":"tab","focus":True})["handle"])
    start = time.monotonic()
    b.call("WebDriver:Navigate", {"url":url})
    while time.monotonic()-start < 65:
        guard()
        state = row["start"] = b.js(STATE, True, token, title)
        if state.get("blocked") or state.get("invalid"):
            return "blocked or player error"
        if (state.get("title") and state.get("expected") and not state["ad"]
                and state.get("time",0) > .25 and state.get("frames",0) > 3):
            break
        time.sleep(1)
    else:
        return "no verified startup"
    row["firstMs"] = round(1000*(time.monotonic()-start))
    row["detail"] = b.js(DETAIL) or {}
    if not row["detail"]:
        return "no player metadata"
    duration = row["detail"].get("duration")
    if not duration or duration - state["time"] < 120:
        return "source too short"
    if not select(b, height):
        return "no requested quality in player menu"
    # A quality change can replace the media element with a paused one.
    # Start that new element once, before sampling. Never restart a stall.
    for attempt in range(35):
        time.sleep(1)
        state = b.js(STATE, attempt == 2, token, title)
        if (state.get("height") == height and not state.get("paused")
                and not state["ad"] and state.get("frames", 0) > 3):
            break
    else:
        row["last"] = state
        return "rendition never stabilized"
    row["rendition"] = b.js(DETAIL)
    b.js("""window.__reiWaitCount=0;
        document.querySelector('#movie_player video').addEventListener('waiting',()=>window.__reiWaitCount++)""")
    samples = row["samples"] = []
    start = time.monotonic()
    for i in range(75):
        guard()
        time.sleep(max(0,start+2*i-time.monotonic()))
        st = b.js(STATE, False, token, title)
        s = sample(b)
        samples.append(dict(t=time.monotonic()-start, state=st, info=b.js(DETAIL) or {},
                            gpu=gpu.sample(b.root), cpu=s["cpu"], count=s["count"],
                            commit=s["commit"], privateWS=s["privateWS"]))
        if st.get("invalid"):
            return "player error"
        if (not st.get("expected") or not st.get("title")
                or st["ad"] or st.get("height") != height):
            return "source or rendition changed"
        first = samples[0]["state"]
        played = st["time"]-first["time"]
        if played >= 120 and samples[-1]["t"] - samples[0]["t"] >= 120:
            frames = st["frames"]-first["frames"]
            if not validate(samples, height):
                return "invalid frame, format, viewport or visibility data"
            row.update(played=played, fps=frames/played, frames=frames,
                       drops=st["dropped"]-first["dropped"], valid=True)
            b.call("WebDriver:Navigate", {"url":"about:blank"})
            time.sleep(10)
            row.update(recovery=sample(b)["commit"], gpuAfter=gpu.sample(b.root))
            return "complete"
        if st.get("ended"):
            return "ended before 120s"
    return "stalled"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("build", nargs="+")
    p.add_argument("--height", type=int, choices=(720,1080,1440), required=True)
    p.add_argument("--clip", choices=VIDEOS, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    server, root = fixture()
    try:
        for entry in args.build:
            guard()
            label, exe = entry.split("=",1)
            row = dict(label=label, clip=args.clip, height=args.height, valid=False)
            url = "https://www.youtube.com/watch?v="+VIDEOS[args.clip][0]
            with tempfile.TemporaryDirectory() as tmp:
                b = Browser(exe, tmp, headless=False)
                gpu = GPU()
                try:
                    row["reason"] = measure(b, gpu, url, args.clip, args.height, root, row)
                except (RuntimeError, TimeoutError) as exc:
                    row["reason"] = type(exc).__name__
                    print(str(exc)[:200])
                finally:
                    gpu.close()
                    b.close()
            with args.out.open("a") as f:
                print(json.dumps(row), file=f)
            print(label, row["reason"], row.get("detail"), row.get("fps"), flush=True)
            if row.get("start", {}).get("blocked"):
                break
    finally:
        server.shutdown()
        server.server_close()
