"""Measure ordinary YouTube playback in a visible, signed-out Rei profile."""
import argparse
import json
from pathlib import Path
import tempfile
import time
from browser import Browser
from live import SITES, switch
from run import sample

VIDEOS={"splashdown":("PLc3_vxTNmM","splashdown"),"apollo":("XSLRMdYSA9M","apollo 11")}
STATE="""
const consent=location.hostname==='consent.youtube.com'||!!document.querySelector('ytd-consent-bump-v2-lightbox,tp-yt-paper-dialog ytd-consent-bump-v2-lightbox');
if(consent){
 const reject=[...document.querySelectorAll('button')].find(b=>/^(reject all|respinge tot|refuză tot)$/i.test(b.innerText.trim()));
 if(reject&&arguments[0])reject.click();
 return {consent:true,rejected:!!reject};
}
const player=document.querySelector('#movie_player');
const v=player?.querySelector('video');
const invalid=!!document.querySelector('ytd-player-error-message-renderer,.ytp-error-content-wrap');
const st={ad:!!player?.classList.contains("ad-showing"),invalid,
 expected:location.hostname==='www.youtube.com'&&new URL(location.href).searchParams.get('v')===arguments[1],
 title:document.title.toLowerCase().includes(arguments[2]),
 blocked:/not a bot|sign in to confirm|confirm you.re not a bot/i.test((document.body?.innerText||'')),
 challenge:location.hostname==='consent.youtube.com'};
if(!v)return st;
if(arguments[0]&&!st.ad&&!invalid){
 v.muted=true;
 if(v.paused&&!v.ended)v.play().catch(()=>{});
}
const q=v.getVideoPlaybackQuality();
return {...st,paused:v.paused,ended:v.ended,time:v.currentTime,ready:v.readyState,
  width:v.videoWidth,height:v.videoHeight,frames:q.totalVideoFrames,dropped:q.droppedVideoFrames,
  waiting:window.__reiWaitCount||0};
"""

def trial(exe,n,clip):
    token,title=VIDEOS[clip]
    video_url="https://www.youtube.com/watch?v="+token
    with tempfile.TemporaryDirectory() as tmp:
        b=Browser(exe,tmp,headless=False)
        row=dict(build=b.identity["display"],trial=n,clip=clip)
        try:
            b.js("window.resizeTo(1280,840)")
            b.call("Marionette:SetContext",{"value":"content"})
            b.call("WebDriver:SetTimeouts",{"pageLoad":30000,"script":8000})
            backgrounds=[]
            for label,url,needle in SITES[:4]:
                handle=b.call("WebDriver:NewWindow",{"type":"tab","focus":True})["handle"]
                switch(b,handle)
                b.call("WebDriver:Navigate",{"url":url})
                backgrounds.append(b.js("return document.title.toLowerCase().includes(arguments[0])&&(document.body?.innerText||'').length>400",needle))
            row["otherPages"]=backgrounds
            handle=b.call("WebDriver:NewWindow",{"type":"tab","focus":True})["handle"]
            switch(b,handle)
            t=time.monotonic()
            b.call("WebDriver:Navigate",{"url":video_url})
            while time.monotonic()-t<55:
                state=b.js(STATE,True,token,title)
                if state.get("blocked") or state.get("invalid"):break
                if state.get("title") and state.get("expected") and not state["ad"] and state.get("time",0)>0.25 and state.get("frames",0)>3:
                    break
                time.sleep(1)
            row["start"]=state
            row["firstObservedMs"]=round((time.monotonic()-t)*1000)
            if state.get("ad") or state.get("invalid") or not state.get("title") or not state.get("expected") or state.get("time",0)<=0.25:
                row["valid"]=False
                return row
            b.js("""window.__reiWaitCount=0;
              document.querySelector('#movie_player video').addEventListener('waiting',()=>window.__reiWaitCount++);""")
            samples=[]
            t=time.monotonic()
            for i in range(16):
                time.sleep(max(0,t+i*2-time.monotonic()))
                state=b.js(STATE,False,token,title)
                s=sample(b)
                samples.append(dict(t=round(time.monotonic()-t,3),state=state,commit=s["commit"],
                                    privateWS=s["privateWS"],cpu=s["cpu"],count=s["count"]))
                if state.get("ad") or state.get("ended") or state.get("invalid"):break
            row["samples"]=samples
            first,last=samples[0]["state"],samples[-1]["state"]
            row["played"]=last.get('time',0)-first.get('time',0)
            row["frames"]=last.get('frames',0)-first.get('frames',0)
            row["drops"]=last.get('dropped',0)-first.get('dropped',0)
            row["valid"]=all(backgrounds) and row["played"]>=27 and row["frames"]>0 and all(
                x["state"].get("expected") and not x["state"].get("ad") for x in samples)
            return row
        finally:b.close()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("exe",nargs="+")
    p.add_argument("--runs",type=int,default=3)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--clip",choices=VIDEOS,default="splashdown")
    p.add_argument("--start",type=int,default=0)
    args=p.parse_args()
    for i in range(args.start,args.start+args.runs):
        for exe in args.exe[::1 if i%2==0 else -1]:
            row=trial(exe,i,args.clip)
            with args.out.open("a") as out:
                print(json.dumps(row),file=out)
            print(row["build"],i,row["valid"],row["start"],row.get("played"),row.get("frames"),row.get("drops"),flush=True)
            if not row["valid"] and (row["start"].get("blocked") or row["start"].get("consent")):
                raise SystemExit("YouTube requires interaction")
