const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync('demo/sprint.html','utf8');
const ctx=vm.createContext({});
vm.runInContext(html.match(/<script id="engine">([\s\S]*?)<\/script>/)[1],ctx);
const base={area:330,supply:400,rent:300,mg:90,other:20,deposit:5000,fit:240,draft:430,
            limit:450,tax:'net',included:'no',overlap:'no'};
const fixtures=[
 [{},471.5,true],[{tax:'gross'},432.5,false],[{included:'yes'},372.5,false],
 [{overlap:'yes'},451.5,true],[{included:'yes',overlap:'yes'},352.5,false],
 [{deposit:0},459,true],[{fit:0},461.5,true],[{mg:0},372.5,false],
 [{limit:471.5},471.5,false],[{draft:500,limit:480},471.5,true],
 [{area:401}],[{area:0}],[{supply:NaN}],[{mg:NaN}],[{mg:-1}],
 [{tax:''}],[{included:''}],[{overlap:''}],[{deposit:null}],[{fit:Infinity}]
];
fixtures.forEach(([patch,cost,flip],i)=>test('quote '+(i+1),()=>{
 const d={...base,...patch};
 if(cost===undefined)return assert.throws(()=>ctx.quote(d));
 const r=ctx.quote(d);
 assert.equal(r.cost,cost);assert.equal(r.flip,flip);
 assert.ok(Math.abs(r.py-cost/99.825)<1e-8);
}));
test('all frozen scenario records match the replay',()=>{
 const [header,...rows]=fs.readFileSync('experiments/cycle/sprint/paired.csv','utf8').trim().split(/\r?\n/);
 const data=rows.map(line=>Object.fromEntries(line.split(',').map((v,i)=>[header.split(',')[i],v]))).filter(r=>r.seed==='160270102');
 assert.equal(data.length,11);
 assert.deepEqual(JSON.parse(vm.runInContext('JSON.stringify(records)',ctx)),data);
 assert.doesNotMatch(html,/fetch\(|localStorage|XMLHttpRequest|sendBeacon|<form\b/);
});
