const assert=require('node:assert/strict'),E=require('./engine');
const configs={soccer:{a:1.6,b:1.6,shared:.2},nba:{poss:100,a1:.05,a2:.35,a3:.13,a4:.002,b1:.05,b2:.35,b3:.13,b4:.002},nfl:{drives:11,atd:.23,afg:.16,btd:.23,bfg:.16},tennis:{a:.65,b:.65,sets:3},mlb:{a:4.2,b:4.2,ka:3,kb:3},mma:{fa:.12,fb:.12,da:.5,rounds:3},darts:{a:.72,b:.72,legs:6}};
const N=20000;for(const [sport,x] of Object.entries(configs)){const args=[sport,{...x,mode:'advanced'},N,42,'a',0];const r=E.run(...args);assert.equal(r.n,N);assert.ok(Math.abs(r.aw+r.bw+r.tie-1)<1e-9);assert.ok(Math.abs(r.aw-r.bw)<.035);assert.deepEqual(r,E.run(...args));assert.ok(Number.isFinite(r.meanA));console.log(sport,'specialist model symmetric, reproducible:',N*2,'draws')}
assert.ok(Math.abs(E.run('soccer',{mode:'advanced',a:1.6,b:1.6,shared:.2},N,42,'a',0).meanA-1.6)<.04);
assert.ok(Math.abs(E.run('nba',{mode:'advanced',...configs.nba},N,42,'a',0).meanA-114.8)<.3);
assert.ok(Math.abs(E.run('nfl',{mode:'advanced',...configs.nfl},N,42,'a',0).meanA-22.99)<.3);
assert.ok(Math.abs(E.run('mlb',{mode:'advanced',...configs.mlb},N,42,'a',0).meanA-4.2)<.12);
assert.equal(E.run('mma',{mode:'advanced',fa:1,fb:0,da:0,rounds:3},100,42,'a',0).aw,1);
assert.throws(()=>E.run('soccer',{mode:'advanced',a:1,b:2,shared:1.2},100,42,'a',0));
assert.throws(()=>E.run('nfl',{mode:'advanced',...configs.nfl,atd:.9},100,42,'a',0));
assert.throws(()=>E.run('darts',{mode:'advanced',a:.7,b:.7,legs:2.5},100,42,'a',0));
console.log('Analytical moment checks, deterministic extreme, invalid probabilities: PASS');
