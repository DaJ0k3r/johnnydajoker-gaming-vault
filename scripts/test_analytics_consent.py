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
  const tags=[];let reloads=0, launchListener;
  const w={URL, location:{protocol:'https:',hostname:host,pathname:'/',search,origin:'https://'+host,hash:'',reload(){reloads++}},
    navigator:{globalPrivacyControl:gpc},localStorage:{getItem(){return stored},setItem(k,v){if(fail)throw Error('storage blocked');stored=v},removeItem(){stored=null}},
    addEventListener(){},VAULT_CATALOG:[{title:'Krunker',category:'Shooter',status:'verified',type:'GAME',url:'https://krunker.io'},{title:'Resource',type:'RESOURCE',url:'https://example.com/'},{title:'Broken',type:'GAME',status:'broken',url:'https://broken.example/'}]};
  w.top=w.self=w;
  const d={getElementById:n=>elements[n],cookie:'',referrer:'https://example.org/private?token=x',createElement:()=>({}),head:{appendChild:t=>tags.push(t)},addEventListener(t,cb,capture){assert.equal(t,'click');assert.equal(capture,true);launchListener=cb;}};
  vm.runInNewContext(source,{window:w,document:d});
  function click(href,selector='a.launch',excluded=false,hidden=false){
    const link={href,hidden,closest(s){return excluded?{}:null;}};
    launchListener?.({target:{closest(s){return s.split(', ').includes(selector)?link:null;}}});
  }
  return {w,e:elements,tags,reloads:()=>reloads,click};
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
a=mock({stored:'granted'});
for(const selector of ['a.launch','a.vault-rail-item','#featuredlink','#daily-play','#roulette-play','.carbon-feature a','.pick-card a','a.new-drop-card','a.mini-game']){
  const n=a.w.dataLayer.length;
  a.click('https://krunker.io/',selector);
  assert.equal(a.w.dataLayer.length,n+1);
  assert.equal(a.w.dataLayer.at(-1)[1],'vault_game_launch');
  assert.equal(a.w.dataLayer.at(-1)[2].game_name,'Krunker');
}
const n=a.w.dataLayer.length;
a.click('https://example.com/');a.click('https://broken.example/');a.click('https://unknown.example/');a.click('https://krunker.io/','a.launch',true);a.click('https://krunker.io/','a.launch',false,true);a.click('https://krunker.io/','a.unrelated');
assert.equal(a.w.dataLayer.length,n);
a=mock();a.click('https://krunker.io/');assert.equal(a.tags.length,0);
a=mock({stored:'denied'});a.click('https://krunker.io/');assert.equal(a.tags.length,0);
const html=fs.readFileSync('index.html','utf8');
assert.equal(html.includes("vaultTrack('vault_game_launch'"),false);
console.log('PASS GA4 consent, privacy, host and launch coverage checks');
"""
        subprocess.run(["node", "-e", code], cwd=ROOT, check=True)

if __name__ == "__main__":
    unittest.main()
