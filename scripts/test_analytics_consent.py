#!/usr/bin/env python3
"""Exercise actual GA4 loader in a simulated DOM without contacting Google."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class AnalyticsConsentTests(unittest.TestCase):
    def test_loader(self):
        code = r"""
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const source = fs.readFileSync('js/analytics-consent.js','utf8');
function mock({host='johnnydajoker.com', stored=null, search='', gpc=false, fail=false}={}) {
  const elements={};
  for(const name of ['analytics-consent','analytics-settings','analytics-status','analytics-allow','analytics-decline'])
    elements[name]={hidden:true,textContent:'',addEventListener(t,cb){this[t]=cb}};
  const tags=[];let reloads=0;
  const w={URL, location:{protocol:'https:',hostname:host,pathname:'/',search,origin:'https://'+host,hash:'',reload(){reloads++}},
    navigator:{globalPrivacyControl:gpc},localStorage:{getItem(){return stored},setItem(k,v){if(fail)throw Error('storage blocked');stored=v},removeItem(){stored=null}},
    addEventListener(){},VAULT_CATALOG:[{title:'Krunker',category:'Shooter',status:'verified'}]};
  w.top=w.self=w;
  const d={getElementById:n=>elements[n],cookie:'',referrer:'https://example.org/private?token=x',createElement:()=>({}),head:{appendChild:t=>tags.push(t)}};
  vm.runInNewContext(source,{window:w,document:d});
  return {w,e:elements,tags,reloads:()=>reloads};
}
let a=mock();
assert.equal(a.tags.length,0);
assert.equal(a.e['analytics-consent'].hidden,false);
a.e['analytics-decline'].click();assert.equal(a.tags.length,0);
a=mock();a.e['analytics-allow'].click();assert.equal(a.tags.length,1);
assert.equal(a.tags[0].src,'https://www.googletagmanager.com/gtag/js?id=G-Y1NKE906L3');
assert.equal(a.w.dataLayer[3][2].page_referrer,'https://example.org/');
assert.equal(a.w.dataLayer[3][2].allow_google_signals,false);
a.e['analytics-allow'].click();assert.equal(a.tags.length,1);
a.w.madhouseTrack('vault_game_launch',{game_name:'Krunker'});
assert.equal(a.w.dataLayer.at(-1)[2].game_name,'Krunker');
const before=a.w.dataLayer.length;
a.w.madhouseTrack('vault_game_launch',{game_name:'custom private title'});
assert.equal(a.w.dataLayer.length,before);
a.e['analytics-decline'].click();assert.equal(a.w['ga-disable-G-Y1NKE906L3'],true);assert.equal(a.reloads(),1);
assert.equal(mock({stored:'granted'}).tags.length,1);
assert.equal(mock({host:'daj0k3r.github.io',stored:'granted'}).tags.length,0);
assert.equal(mock({search:'?vault-admin=1',stored:'granted'}).tags.length,0);
assert.equal(mock({stored:'granted',gpc:true}).tags.length,0);
a=mock({fail:true});a.e['analytics-allow'].click();assert.equal(a.tags.length,0);
console.log('PASS GA4 consent, privacy and host checks');
"""
        subprocess.run(["node", "-e", code], cwd=ROOT, check=True)

if __name__ == "__main__":
    unittest.main()
