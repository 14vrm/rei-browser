"""Time canonical serialization in the real Remote Settings worker."""
import argparse
import json
import tempfile
import time

from browser import Browser
from run import sample
from sweep import guard

BENCH = r"""
const done=arguments[arguments.length-1],kind=arguments[0];
const {RemoteSettingsWorker:w}=ChromeUtils.importESModule("resource://services-settings/RemoteSettingsWorker.sys.mjs");
const {CanonicalJSON}=ChromeUtils.importESModule("resource://gre/modules/CanonicalJSON.sys.mjs");
(async()=>{
const entries=Array.from({length:kind=='delta'?12000:1800},(_,i)=>({id:'id-'+String(i).padStart(6,'0'),
 last_modified:1234, name:'type-"a"'+i,value:kind=='delta'?'ok':('sample record with \ / " and more '.repeat(20)+i),
 metadata:{level:0,mode:kind=='mixed'?'\u2603\n\u0000\u00e9':'example',enabled:true}}));
const records=kind=='delta'?[...entries,...entries.map((r,i)=>({...r,deleted:i%3===0,last_modified:1235}))]:entries;
const expected=CanonicalJSON.stringify({data:kind=='delta'?records.slice(entries.length).filter(r=>!r.deleted):entries,last_modified:'999'});
let times=[];
for(let i=0;i<6;i++){
 const start=performance.now();
 const val=await w.canonicalStringify(records,999);
 const delta=performance.now()-start;
 if(val!==expected)throw Error("output mismatch");
 if(i)times.push(delta);
}
return {times,bytes:expected.length}
})().then(done,e=>done(String(e)));
"""


def measure(entry):
    label, exe = entry.split("=", 1)
    guard()
    with tempfile.TemporaryDirectory() as profile:
        b = Browser(exe, profile, headless=True)
        try:
            time.sleep(3)
            for kind in ("text", "delta", "mixed"):
                guard()
                result = b.js(BENCH, kind, wait=True)
                if not isinstance(result, dict) or len(result["times"]) != 5:
                    raise RuntimeError(result)
                print(json.dumps(dict(label=label, kind=kind, result=result,
                                      parentCommit=sample(b)["groups"]["browser"]["commit"])), flush=True)
        finally:
            b.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("build", nargs="+", help="label=path")
    for entry in parser.parse_args().build:
        measure(entry)
