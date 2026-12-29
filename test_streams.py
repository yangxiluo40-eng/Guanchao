"""Offline checks for the same matcher and scorer the browser loads."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which('node'), 'Node is optional')
class Subscriptions(unittest.TestCase):
    def test_rules_and_ranking(self):
        js = (Path(__file__).parent / 'static/streams.js').read_text(encoding='utf8')
        fixture = """
const assert=require('node:assert/strict'),crypto=require('node:crypto').webcrypto;
const document={addEventListener(){}},window={},custom=s=>s.startsWith('custom_');
const Hub={extensions:()=>[]},save=()=>{},match=(t,ws)=>ws.some(w=>t.title.includes(w));
const prefs={blocked:['广告'],sub:['Vision'],saved:[],notify:true};
let q='',state={enabled:['github','custom_1'],boards:{
 github:{name:'GitHub',rows:[{title:'lab/Vision',desc:'research'},{title:'lab/tutorial',desc:'Vision'},{title:'广告Vision'}]},
 custom_1:{name:'site',rows:[{title:'news',desc:'Vision'}]},
 paused:{name:'paused',rows:[{title:'Vision'}]}}};
const score=(tab='all',account=[])=>Streams.feed(account,{public:50,private:60,terms:[]},[],tab);
"""
        checks = """
assert.equal(score('followed').length,0);
const [legacy]=prefs.subscriptions;
assert.ok(legacy.onlyTitle&&legacy.notify&&!legacy.feed);
legacy.feed=true;
assert.deepEqual(score('followed').map(t=>t.title),['lab/Vision']);
const rule={...legacy,scope:'selected',sources:['github','custom_1'],onlyTitle:false,none:['tutorial']};
prefs.subscriptions.push(rule);
assert.deepEqual(score('followed').map(t=>t.score),[90,90]);
rule.author='lab';assert.equal(score('followed').length,1);
rule.author='';rule.all=['news'];assert.equal(score('followed').length,2);
rule.sources=['removed'];assert.equal(score('followed').length,1);
legacy.on=false;assert.equal(score('followed').length,0);
rule.sources=['custom_1'];rule.hours=1;assert.equal(score('followed').length,0);
state.boards.custom_1.stamp=Date.now()/1000;
assert.equal(score('followed').length,1);
prefs.lessSources=['custom_1'];
assert.equal(score('followed')[0].score,30);
const priv=[{s:'account:github',title:'secret',group:'private'}];
assert.equal(score('private',priv).length,1);
assert.equal(score('followed',priv).length,1);
assert.ok(!JSON.stringify(prefs).includes('secret'));
let notes=[];
window.Notification=global.Notification=class {static permission='granted';constructor(_,data){notes.push(data.body)}};
Streams.notify();Streams.notify();assert.deepEqual(notes,[]);
state.boards.custom_1.rows.push({title:'Vision news update'});
Streams.notify();Streams.notify();assert.deepEqual(notes,['Vision news update']);
"""
        subprocess.run(['node'], input=(fixture+js+checks).encode(),check=True, timeout=15)
