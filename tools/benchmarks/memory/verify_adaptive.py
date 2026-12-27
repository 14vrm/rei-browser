"""Browser-level b6 checks. Uses loopback and disposable profiles only."""
import sys
import tempfile
import time

from adaptive import BASE, call, until
from browser import Browser
from run import fixture, guard

KEY = "rei.performance.memorySaver."


def check(b, root):
    # Edit an actual form through the remote content context, then leave it.
    b.call("Marionette:SetContext", {"value":"content"})
    b.call("WebDriver:Navigate", {"url":root+"8"})
    b.js("""document.querySelector('input').value='unsaved'""")
    b.call("Marionette:SetContext", {"value":"chrome"})
    b.js(BASE+"""window.reiEdited = g.selectedTab;
      window.reiSafe = g.addTrustedTab(arguments[0]+"3",{skipAnimation:true,userContextId:1});
      window.reiKept = g.addTrustedTab(arguments[0]+"2",{skipAnimation:true});
      window.reiKept.setAttribute("rei-keep-active","true");
      g.selectedTab=g.addTrustedTab(arguments[0]+"1",{skipAnimation:true})""",root)
    until(lambda:b.js(BASE+"""return [g.selectedTab,window.reiSafe,window.reiKept].every(
      t=>t.linkedBrowser.contentTitle?.startsWith('ready-'))"""))
    assert b.js(BASE+"return m.site('127.0.0.1')")
    assert call(b,"return m.run({manual:true,immediate:true})")==0
    assert b.js(BASE+"return m.site('127.0.0.1',true)")
    assert call(b,"return m.run({manual:true,immediate:true})")==1
    assert b.js(BASE+"""return window.reiSafe.hasAttribute("pending") &&
      !window.reiEdited.hasAttribute("pending") && !window.reiKept.hasAttribute("pending")""")
    b.js(BASE+"g.selectedTab=window.reiSafe")
    until(lambda:b.js(BASE+"""return g.selectedBrowser.contentTitle==="ready-3" &&
        !!m.activity.get(g.selectedTab)?.until"""))
    assert b.js(BASE+"return g.selectedTab.userContextId")==1
    b.js(BASE+"g.selectedTab=window.reiEdited")
    b.call("Marionette:SetContext", {"value":"content"})
    assert b.js("return document.querySelector('input').value")=="unsaved"
    b.call("Marionette:SetContext", {"value":"chrome"})
    assert b.js(BASE+"return m.site('example.org')")
    b.js("Services.prefs.setStringPref(arguments[0]+'mode','custom')",KEY)
    print("edited form, selection, site and tab protection, container, restore grace passed")


def playback(b, root):
    b.call("Marionette:SetContext", {"value":"content"})
    b.call("WebDriver:Navigate", {"url":root+"6"})
    b.js("document.querySelector('video').play()")
    until(lambda:b.js("return document.querySelector('video').currentTime>0"))
    b.call("Marionette:SetContext", {"value":"chrome"})
    b.js(BASE+"""window.reiPlaying=g.selectedTab;
       g.selectedTab=g.addTrustedTab(arguments[0]+"2",{skipAnimation:true})""",root)
    until(lambda:b.js(BASE+"return g.selectedBrowser.contentTitle==='ready-2'"))
    assert call(b,"return m.run({manual:true,immediate:true})")==0
    assert b.js(BASE+"return !window.reiPlaying.hasAttribute('pending')")
    print("playing video protected with optional paused-media protection off")


def main(exe):
    guard()
    server,root=fixture()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            b=Browser(exe,tmp,{"media.autoplay.default":0,KEY+"protectMedia":False},headless=True)
            try:
                playback(b,root)
            finally:
                b.close()
        with tempfile.TemporaryDirectory() as tmp:
            for step in range(3):
                b=Browser(exe,tmp,{"browser.privatebrowsing.autostart":step==2},headless=True)
                try:
                    if step==0:
                        check(b,root)
                    elif step==1:
                        assert b.js(BASE+"return m.sites.includes('example.org') && m.policy.mode==='custom'")
                        b.js(BASE+"m.reset()")
                        assert b.js(BASE+"return !m.sites.length && m.policy.mode==='balanced'")
                        print("restart and reset passed")
                    else:
                        time.sleep(1)
                        assert call(b,"return (await m.overview()).open")==0
                        assert b.js(BASE+"return !m.count && !m.timer")
                        print("private-only process excluded from scheduler and counts")
                finally:
                    b.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__=="__main__":
    main(sys.argv[1])
