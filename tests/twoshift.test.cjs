const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync('demo/twoshift.html','utf8'),ctx=vm.createContext({});
vm.runInContext(html.match(/<script id="engine">([\s\S]*?)<\/script>/)[1],ctx);
const base={rent:1000000,common:80000,deposit:10000000,extra:50000,setup:300000,fee:25000,
            minutes:5,wage:20000,gap:0,payer:'remaining',side:'day',night:0};
const calc=options=>ctx.estimate({...base,...options});
function csv(name){
 const [h,...rows]=fs.readFileSync('experiments/cycle/twoshift/'+name+'.csv','utf8').trim().split(/\r?\n/);
 return rows.map(line=>Object.fromEntries(line.split(',').map((v,i)=>[h.split(',')[i],Number.isNaN(Number(v))?v:Number(v)])));
}
test('whole office reconciles for every vacant month and guarantor',()=>{
 const rows=csv('vacancy');
 assert.equal(rows.length,36);
 for(const row of rows){
  const r=calc({gap:row.missing_from_feb,payer:row.payer});
  assert.equal(r.spare,row.remaining_cash_saved);
  assert.ok(Math.abs(r.spareNet-row.remaining_economic_saved)<1e-5);
  assert.equal(r.cm,row.contribution);
  assert.equal(r.income,row.service_revenue);
  assert.equal(r.missing,row.gap_common+row.gap_rent);
 }
});
test('day and night differences stay separate',()=>{
 const rows=csv('sensitivity');
 assert.equal(rows.length,100);
 for(const v of rows){
  const r=calc({rent:v.rent,night:v.night_extra,minutes:v.minutes});
  assert.ok(Math.abs(r.net-v.day_net)<1e-5);
  assert.ok(Math.abs(r.nightNet-v.night_net)<1e-5);
  assert.equal(r.cash-12*v.night_extra,v.night_cash);
 }
 assert.equal(calc({side:'night',night:100000,gap:3}).spare,2985000);
});
test('pure rent and invalid scenarios',()=>{
 const rent=calc({common:0,fee:0,setup:0,extra:0,minutes:0});
 assert.equal(rent.recurring,500000);
 assert.equal(rent.net,6000000);
 for(const v of [{gap:12},{rent:3},{rent:NaN},{wage:-1},{minutes:121},{side:'both'},{payer:'nobody'}]){
  assert.throws(()=>calc(v));
 }
 assert.doesNotMatch(html,/fetch\(|localStorage|XMLHttpRequest|sendBeacon|<form\b/);
});
