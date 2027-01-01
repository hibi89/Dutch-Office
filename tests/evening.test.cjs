const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync('demo/evening.html','utf8');
const ctx=vm.createContext({});
vm.runInContext(html.match(/<script id="engine">([\s\S]*?)<\/script>/)[1],ctx);
const fixture={count:2,price:220000,other:32000,visits:8,rent0:1000000,credit:50000,fee:90000,diy:90000,
               dayCost:10000,guestCost:10000,ownerCost:30000,support:5000,idle:5000,active:5000};
const calc=changes=>ctx.calc({...fixture,...changes});
test('daytime rent and direct administration',()=>{
 const r=calc({});
 assert.equal(r.day,80000);assert.equal(r.rent,900000);
 assert.equal(r.saves,0);assert.equal(calc({diy:30000}).saves,-60000);
 assert.equal(r.guest,26000);assert.equal(r.minimum,8);
 assert.equal(calc({visits:7}).guest,-6000);
 assert.equal(calc({other:0}).minimum,null);
 assert.equal(calc({count:0}).guest,null);
 assert.equal(calc({other:28750}).minimum,9);
});
test('all matched room prices and occupancies reconcile to the Python output',()=>{
 const [columns,...rows]=fs.readFileSync('experiments/cycle/evening/rooms.csv','utf8').trim().split(/\r?\n/);
 let checked=0;
 for(const row of rows){
  const r=Object.fromEntries(row.split(',').map((s,i)=>[columns.split(',')[i],Number(s)]));
  if(r.buyers!==2)continue;
  const v=calc({count:r.paying,price:r.net_per_block*22/10,fee:r.fee_active,credit:r.credit*2});
  for(const k of ['day','owner','service','fee'])assert.equal(v[k],r[k]);
  checked++;
 }
 assert.equal(checked,15);
});
test('bad inputs and external writes excluded',()=>{
 for(const patch of [{count:3},{count:-1},{rent0:0},{price:0},{other:NaN},{support:Infinity},{fee:null},{visits:9},{visits:1.1}]){
  assert.throws(()=>calc(patch));
 }
 assert.doesNotMatch(html,/fetch\(|localStorage|XMLHttpRequest|sendBeacon|<form\b/);
});
