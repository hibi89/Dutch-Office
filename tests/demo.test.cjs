const test=require('node:test'), assert=require('node:assert/strict'),vm=require('node:vm')
const html=require('node:fs').readFileSync(__dirname+'/../demo/index.html','utf8')
const fields=Object.fromEntries([...html.matchAll(/id="(.*?)"/g)].map(m=>[m[1],{}]))
fields.n.value=19
fields.prior.checked=true
fields.reserve.valueAsNumber=20
const ctx={document:{getElementById:id=>fields[id],addEventListener:()=>{}}}
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],ctx)
test('grace and invalid balance',()=>{
 assert.equal(fields.rate.textContent,'20만 원')
 assert.equal(fields.end.textContent,'0만 원')
 fields.reserve.valueAsNumber=NaN
 ctx.draw()
 assert.equal(fields.gap.textContent,'—')
})
test('all occupancy levels and both grace states',()=>{
 for(let n=0;n<=20;n++)for(const prior of [true,false]){
 const q=ctx.quote(n,prior,20)
 assert.equal(q.total,n*(prior||n===20?20:n<16?30:25))
 assert.equal(q.end-q.gap,20+q.total-400)
 }
 assert.throws(()=>ctx.quote(21,true,0))
})
