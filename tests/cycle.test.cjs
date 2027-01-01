const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const html=fs.readFileSync("demo/cycle.html","utf8");
const ctx=vm.createContext({});
const engine=html.match(/<script id="engine">([\s\S]*?)<\/script>/)[1];
vm.runInContext(engine,ctx);
const cases=vm.runInContext("siteExamples",ctx);
const read=name=>{
  const [header,...rows]=fs.readFileSync("experiments/cycle/results/"+name+".csv","utf8")
                           .trim().split(/\r?\n/).map(x=>x.split(","));
  return rows.map(line=>Object.fromEntries(header.map((h,i)=>[h,line[i]])));
};
const close=(a,b)=>assert.ok(Math.abs(a-Number(b))<.00001,String(a)+" vs "+String(b));
const inputs=Object.fromEntries([...html.matchAll(/<input [^>]*value="(-?[\d.]+)" id="(\w+)"/g)]
                                 .map(m=>[m[2],Number(m[1])]));
const defaults={...inputs,plan:"fixed",service:"C",tax:"net"};
test("static owner, room bounds, tariffs and two-zone Poisson rates match Python",()=>{
  const rows=read("boundaries").filter(x=>x.market==="base");
  assert.equal(rows.length,20);
  for(const r of rows){
    const v=ctx.buildingCalc({...defaults,...cases[r.site],cap:+r.cap,plan:r.plan});
    close(v.alt,r.alternative);
    close(v.setup,r.setup);
    close(v.full.gap,r.owner_full_margin);
    close(v.full.unit,r.price_full);
    close(v.floor,r.gross_floor_full);
    close(v.monthly,r.monthly_requests_lower);
    assert.equal(v.grace.join("|"),r.grace_all);
    assert.equal(v.ok.join("|"),r.occupied_all);
    assert.equal(v.pre,r.pre_rate_80_bound?+r.pre_rate_80_bound:null);
  }
});
test("all parity screens match including the 33-seat cap and self management",()=>{
  const data=read("competition");
  assert.equal(data.length,48);
  for(const r of data){
    const v=ctx.buildingCalc({...defaults,...cases[r.site],cap:+r.cap,service:r.model,price:+r.gross});
    close(v.full.gap,r.owner_margin);
    close(v.vacancy,r.vacancy_needed);
    close(v.floor,r.gross_floor);
    close(v.compass,r.GP1);
  }
  assert.throws(()=>ctx.buildingCalc({...defaults,cap:34}));
  assert.equal(ctx.buildingCalc({...defaults,cap:32,share:100}).pre,null);
  assert.equal(ctx.buildingCalc({...defaults,cap:32,qualify:0}).monthly,null);
  close(ctx.buildingCalc({...defaults,tax:"gross",mgmt:154,rent:415.8}).alt,
        ctx.buildingCalc(defaults).alt);
});
test("report cash, labor, capacity, and denominator agree with the simulation",()=>{
  for(const row of read("sales")){
    const v=ctx.productCalc({...inputs,gross:+row.gross,hours:+row.production_hours,
                             inquiries:+row.inquiries,eligible:100});
    close(v.main.unit,row.pre_acquisition_cm);
    close(v.capacity,row.capacity);
    assert.equal(v.main.need,row.paid_needed?+row.paid_needed:null);
    assert.equal(v.main.possible,Boolean(+row.attainable));
  }
  for(const row of read("report_month")){
    const v=ctx.productCalc({...inputs,orders:+row.orders,refunds:+row.refunds});
    close(v.cash,row.cash_before_owner_pay);
    close(v.profit,row.economic_profit);
  }
  assert.equal(ctx.productCalc({...inputs,refunds:17}).feasible,false);
  assert.equal(ctx.productCalc({...inputs,eligible:10}).main.possible,false);
  assert.equal(ctx.productCalc({...inputs,limit:10}).feasible,false);
});
test("unique element ids and no remote scripts, persistence or form submission",()=>{
  const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  assert.equal(new Set(ids).size,ids.length);
  assert.doesNotMatch(html,/fetch\(|XMLHttpRequest|<form\b|<script\s+src|localStorage|sendBeacon/);
  assert.match(html,/default-src 'none'/);
  for(const m of html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)) new vm.Script(m[1]);
});

test("fresh case and value gates match independently exported tables",()=>{
  const d={...defaults,...cases.Y1};
  for(const r of read("replication_edges").filter(r=>r.site==="Y1")){
    const calc=ctx.buildingCalc({...d,cap:+r.cap,service:r.model});
    close(calc.full.gap,r.full_margin);
    assert.equal(calc.pre,r.pre_rate_80_bound?+r.pre_rate_80_bound:null);
  }
  const v=ctx.informationCalc(inputs,inputs);
  assert.equal(v.top,281350);
  assert.equal(v.bottom,308888);
  assert.equal(v.possible,false);
  assert.equal(ctx.informationCalc({...inputs,accuracy:91},inputs).possible,true);
  assert.equal(ctx.informationCalc({...inputs,accuracy:89},inputs).possible,false);
  assert.equal(ctx.informationCalc({...inputs,accuracy:70},inputs).top,0);
  assert.equal(ctx.informationCalc({...inputs,lowState:200000},inputs).perfect,0);
  for(const r of read("refined_window")){
    const val=ctx.informationCalc({...inputs,accuracy:+r.accuracy*100,taxBack:+r.vat_recovered?"yes":"no"},
        {...inputs,eligible:100,orders:+r.orders,hours:4.5});
    assert.ok(Math.abs(val.top-Number(r.ceiling))<=1);
    assert.equal(val.bottom,r.floor?+r.floor:null);
  }
});

test("steady and opening headcounts use separate thresholds at every integer capacity",()=>{
  const table=read("fee_bounds").filter(x=>x.case==="base");
  assert.equal(table.length,212);
  for(const row of table){
    const v=ctx.buildingCalc({...defaults,...cases[row.site],cap:+row.cap,plan:row.plan,service:row.model});
    assert.equal(v.launch,+row.launch);
    assert.equal(v.ok[0]??null,row.steady_min?+row.steady_min:null);
    assert.equal(v.viable,row.viable_at_or_above_launch?+row.viable_at_or_above_launch:null);
    assert.equal(v.viableRate,row.pre_rate_bound?+row.pre_rate_bound:null);
    assert.equal(v.floor,+row.full_gross_required);
  }
  const v=ctx.buildingCalc({...defaults,...cases.Y1,cap:32,service:"C_light"});
  assert.deepEqual([v.ok[0],v.pre,v.viable,v.viableRate],[24,25,26,27]);
});
