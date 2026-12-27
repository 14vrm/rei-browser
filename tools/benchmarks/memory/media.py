"""Smoke tests for local media and web APIs. Never request real device access."""
import argparse
import json
import subprocess
import tempfile
import threading
from http.server import ThreadingHTTPServer
import imageio_ffmpeg
import run
from browser import Browser

SCRIPT = """
const done=arguments[arguments.length-1];
(async()=>{
 const result={};
 async function check(name,fn){
   try {result[name]=!!(await fn())}catch(e){result[name]=e.name}
 }
 await check('offlineMix',async()=>{
   const ctx=new OfflineAudioContext(2,44100,44100);
   const source=ctx.createBufferSource();
   const buffer=ctx.createBuffer(1,44100,44100);
   const input=new Float32Array(44100);
   for(let i=0;i<input.length;i++)input[i]=((i%1000)-500)/2000;
   buffer.copyToChannel(input,0);
   source.buffer=buffer;
   const analyser=ctx.createAnalyser();
   source.connect(ctx.createDynamicsCompressor()).connect(analyser).connect(ctx.destination);
   source.start();
   const output=await ctx.startRendering();
   const samples=new Float32Array(44100);
   output.copyFromChannel(samples,0);
   const frequencies=new Float32Array(analyser.frequencyBinCount);
   analyser.getFloatFrequencyData(frequencies);
   return samples.every(Number.isFinite)&&samples.some(x=>Math.abs(x)>0.01)&&
     output.getChannelData(1).length===44100&&frequencies.some(Number.isFinite);
 });
 await check('video',async()=>{
   const v=document.querySelector('video');
   await v.play();
   const t=v.currentTime;
   await new Promise(r=>setTimeout(r,500));
   return !v.paused&&v.videoWidth===480&&v.currentTime!==t;
 });
 await check('rtcOffer',async()=>{
   const pc=new RTCPeerConnection({iceServers:[]});
   try {pc.createDataChannel('fixture');return (await pc.createOffer()).type==='offer'}
   finally{pc.close()}
 });
 await check('mediaDevices',async()=>Array.isArray(await navigator.mediaDevices.enumerateDevices()));
 await check('screenShareAPI',()=>typeof navigator.mediaDevices.getDisplayMedia==='function');
 await check('quota',async()=>(await navigator.storage.estimate()).quota>0);
 await check('webgl',()=>{
   const gl=document.createElement('canvas').getContext('webgl');
   if(!gl)return false;
   gl.clearColor(0,0,0,1);gl.clear(gl.COLOR_BUFFER_BIT);
   return gl.getError()===gl.NO_ERROR;
 });
 await check('canvasFrames',async()=>{
   const c=document.createElement('canvas').getContext('2d');
   for(let i=0;i<20;i++){await new Promise(requestAnimationFrame);c.fillRect(i,i,10,10)}
   return c.getImageData(12,12,1,1).data[3]!==0;
 });
 return result;
})().then(done,e=>done({error:e.name}));
"""

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("exe")
    args=p.parse_args()
    run.VIDEO=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),"-loglevel","error","-f","lavfi","-i",
        "testsrc2=size=480x270:rate=24","-t","2","-c:v","libvpx","-f","webm","pipe:1"])
    with ThreadingHTTPServer(("127.0.0.1",0),run.Fixture) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        for mode,prefs in [("default",{}),("hardware",{"privacy.fingerprintingProtection.overrides":
            "+DiskStorageLimit,+WebGLRendererConstant,+WebGLVendorSanitize,+AudioContext,+NavigatorHWConcurrency"}),
            ("enhanced",{"privacy.resistFingerprinting":True})]:
            with tempfile.TemporaryDirectory() as tmp:
                b=Browser(args.exe,tmp,prefs,headless=True)
                try:
                    b.call("Marionette:SetContext",{"value":"content"})
                    b.call("WebDriver:Navigate",{"url":f"http://127.0.0.1:{server.server_port}/6"})
                    print(json.dumps(dict(build=b.identity["display"],mode=mode,
                                          results=b.js(SCRIPT,wait=True))),flush=True)
                finally:
                    b.close()
        server.shutdown()
