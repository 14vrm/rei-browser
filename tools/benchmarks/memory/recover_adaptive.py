"""Crash recovery of pending tabs. Only terminate the process we just launched."""
import sys
import tempfile
import time
from pathlib import Path

from adaptive import BASE, call, until
from browser import Browser
from run import fixture, guard


def recovery(exe, root, profile):
    prefs={"browser.startup.page":3,"browser.sessionstore.interval":2000,
           "browser.sessionstore.resume_from_crash":True}
    guard()
    b=Browser(exe,profile,prefs,headless=True)
    try:
        b.js(BASE+"""for (let i=0;i<3;i++){
            const t=g.addTrustedTab(arguments[0]+i,{skipAnimation:true});
            if(!i)g.selectedTab=t;
        }""",root)
        until(lambda:b.js(BASE+"return all().filter(t=>t.linkedBrowser.contentTitle?.startsWith('ready-')).length===3"))
        b.js("""window.written=false;
           Services.obs.addObserver(function written(){
             Services.obs.removeObserver(written,"sessionstore-state-write-complete");
             window.written=true;
           },"sessionstore-state-write-complete")""")
        assert call(b,"return m.run({manual:true, immediate:true})")==2
        until(lambda:b.js("return window.written"))
        time.sleep(5)
        assert Path(profile).resolve()==b.profile.resolve()
        assert str(b.profile) in b.root.cmdline() and b.root.pid==b.proc.pid
        b.proc.kill()
        b.proc.wait(10)
    finally:
        if b.proc.poll() is None:
            b.close()
        else:
            b.stream.close()
            b.sock.close()
    time.sleep(3)
    b=Browser(exe,profile,prefs,headless=True)
    try:
        until(lambda:b.js(BASE+"""return all().filter(t=>t.linkedBrowser.currentURI.spec.startsWith(arguments[0])).length===3""",root))
        for i in range(3):
            b.js(BASE+"g.selectedTab=all().find(t=>t.linkedBrowser.currentURI.spec===arguments[0])",root+str(i))
            until(lambda:b.js(BASE+"return g.selectedBrowser.contentTitle===arguments[0]","ready-"+str(i)))
        print("restored selected and both previously pending fixtures")
    finally:
        b.close()


if __name__=="__main__":
    server,root=fixture()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            recovery(sys.argv[1],root,tmp)
    finally:
        server.shutdown()
        server.server_close()
