import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import * as policy from "../src/zen/common/sys/ReiMemoryPolicy.sys.mjs";

const { pressure, MiB, MINUTE, timeout, importance, excepted, grace, protectedTab } = policy;
test("pressure scales by physical RAM and recovers with hysteresis", () => {
  for (const size of [4, 8, 12, 16, 32]) {
    const total = size * 1024 * MiB;
    const scale = Math.min(2, size / 8) * MiB;
    for (const [mb, expected] of [[3300,0],[2700,1],[1800,2],[750,3],[400,4]]) {
      assert.equal(pressure({ total, available: mb * scale }),expected);
    }
    assert.equal(pressure({ total, available: 2100 * scale },2),2);
    assert.equal(pressure({ total, available: 2500 * scale },2),1);
  }
  assert.equal(pressure({ signal:3 }),3);
  assert.equal(pressure({ commitFree:300*MiB }),4);
  assert.equal(pressure({}),0);
});

test("deadlines honor mode, workspace, pressure, and restoration grace", () => {
  const p={mode:"balanced",workspaceTimeout:20,hibernate:true};
  assert.equal(timeout(p,0,false),45*MINUTE);
  assert.equal(timeout(p,0,true),20*MINUTE);
  assert.equal(timeout({...p,mode:"conservative"},0,false),120*MINUTE);
  assert.equal(timeout({...p,mode:"aggressive"},0,false),15*MINUTE);
  assert.equal(timeout({...p,mode:"custom",inactivityTimeout:90},0,false),90*MINUTE);
  assert.equal(timeout(p,4,false),MINUTE);
  assert.ok(grace(3)>grace(1));
  assert.equal(grace(100),120*MINUTE);
});

test("site matching requires a hostname boundary", () => {
  const sites=[policy.normalizeHost("https://ExAmple.org/")];
  assert.ok(excepted("a.example.org.",sites));
  assert.ok(!excepted("notexample.org",sites));
  assert.ok(!excepted("example.org.attacker.test",sites));
  for(const bad of ["https://x:pw@test","file:///","https://a/b","a b",""]) {
    assert.equal(policy.normalizeHost(bad),"");
  }
});

test("recent visits and reloads offset memory weight while pins rank last", () => {
  const base={age:60*MINUTE,bytes:0,visits:0,restores:0};
  for(const extra of [{away:true},{exclusive:true},{bytes:40*MiB}]) {
    assert.ok(importance({...base,...extra})>importance(base));
  }
  for(const extra of [{visits:3},{restores:2},{pinned:true,away:true}]) {
    assert.ok(importance({...base,...extra})<importance(base));
  }
});

test("hard safety gates override every mode", () => {
  for (const key of ["selected","visible","split","glance","private","pending","busy",
    "closed","unsafe","sharing","pip","dialog","undiscardable","playing","printing",
    "editing","upload","restoring","kept","exception"]) {
    assert.ok(protectedTab({[key]:true},{}),key);
  }
  assert.ok(protectedTab({pinned:true},{protectPinned:true}));
  assert.ok(protectedTab({essential:true},{protectEssentials:true}));
  assert.ok(protectedTab({media:true},{protectMedia:true}));
  assert.ok(!protectedTab({pinned:true},{}));
});

// Run the production scheduler with a deterministic clock and a deferred
// Gecko session flush. No browser needs to wait an hour to test expiry.
function harness() {
  let now = 10**12;
  let discarded = 0;
  let enabled = true;
  const pending = new Set();
  const observers = new Set();
  const win = {document:{documentElement:{toggleAttribute() {}},getElementById(){}},
    addEventListener(){},removeEventListener(){},gZenWorkspaces:{activeWorkspace:"a"}};
  const frame={hasActivePeerConnections:()=>false,getActor:()=>({sendQuery:async()=>true})};
  const browser={isConnected:true,isRemoteBrowser:true,currentURI:{scheme:"https",asciiHost:"site.test"},
    browsingContext:{currentWindowGlobal:frame,children:[]}};
  const tab={ownerDocument:{defaultView:win.document.defaultView=win},linkedBrowser:browser,
    isConnected:true,hasAttribute:()=>false,getAttribute:()=>"b",setAttribute(){},lastAccessed:now};
  win.gBrowser={tabs:[tab],getTabDialogBox:()=>({_tabDialogManager:{_dialogs:[]}}),
    prepareDiscardBrowser:async()=>{},discardBrowser:()=>{discarded++;return true}};
  const prefs={getBoolPref:(key,def)=>key.endsWith("memorySaver.enabled")?enabled:def,
    getIntPref:(_,def)=>def,getStringPref:(_,def)=>def,
    getDefaultBranch:()=>({setStringPref(){},setBoolPref(){},setIntPref(){}}),
    addObserver(){},removeObserver(){}};
  const src=readFileSync("src/zen/common/sys/ReiMemoryManager.sys.mjs","utf8");
  const m=vm.runInNewContext(src.slice(src.indexOf("const lazy =")).replace(
    "export const ReiMemoryManager = new MemoryManager();","new MemoryManager()"),{
      ...policy,Date:{now:()=>now},console,
      setTimeout:fn=>{pending.add(fn);return fn},clearTimeout:id=>pending.delete(id),
      PrivateBrowsingUtils:{isWindowPrivate:()=>false},
      Services:{prefs,wm:{getEnumerator:()=>[win]},obs:{
        addObserver:(_,name)=>observers.add(name),removeObserver:(_,name)=>observers.delete(name)}},
      ChromeUtils:{defineESModuleGetters(obj){Object.assign(obj,{
        webrtcUI:{browserHasStreams:()=>false},
        TabUnloader:{getSortedTabs:async()=>[{tab}],isDiscardable:()=>true}})}},
    });
  m.attach(win);
  return {m,win,tab,browser,frame,advance:n=>{now+=n*MINUTE},count:()=>discarded,
    pending,observers,disable(){enabled=false;m.observe(null,"nsPref:changed")}};
}

test("one timer, inactive workspace expiry, cooldown and teardown",async()=>{
  const h=harness();
  h.m.attach(h.win);
  assert.equal(h.pending.size,1);
  h.advance(19);
  assert.equal(await h.m.run(),0);
  h.advance(2);
  assert.equal(await h.m.run(),1);
  assert.equal(await h.m.run(),0);
  h.m.detach(h.win);
  assert.equal(h.pending.size,0);
  assert.equal(h.observers.size,0);
});

test("activation, navigation, closure or disabling while flushing cancels discard",async()=>{
  for(const change of [h=>{h.tab.selected=true},h=>{h.tab.closing=true},
    h=>{h.browser.browsingContext.currentWindowGlobal={...h.frame}},h=>h.disable(),
    h=>{h.frame.hasBeforeUnload=true},h=>{h.tab.group={hasAttribute:()=>true}},
    h=>{h.frame.hasActivePeerConnections=()=>true}]) {
    const h=harness();
    h.advance(90);
    h.win.gBrowser.prepareDiscardBrowser=async()=>change(h);
    assert.equal(await h.m.run(),0);
    assert.equal(h.count(),0);
  }
});
