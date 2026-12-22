// Run from the repository root with Node. Use the actual page code and published JSON.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const nodes = {}
const document = {
  querySelector: s => nodes[s] ??= {getContext: () => ({fillRect(){}})},
  addEventListener(){}
}
const window = {scrollTo(){}, addEventListener(){}}
const localStorage = {setItem(k,v){this[k]=v}, getItem(k){return this[k]}}
const fetch = async p => ({
  ok: true,
  json: () => JSON.parse(fs.readFileSync(p.startsWith('../') ? 'docs/'+p.slice(3) : 'docs/explore/'+p))
})
const source = fs.readFileSync('docs/explore/index.html','utf8').split('<script>')[1].split('</script>')[0]
let randomSeed=1223
Math.random=()=>(randomSeed=Math.imul(randomSeed,1664525)+1013904223>>>0)/4294967296
const app = source.slice(0,source.lastIndexOf('init().catch'))
eval(app + `
function check(){
let seed=8243
const rnd=n=>Math.floor(((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)*n)
const pool=[...topics.values()].filter(t=>!t.hidden)
console.log(pool.length,[...byTrait].map(([k,v])=>k+'='+v.length).join(' '));
const spec=JSON.parse(fs.readFileSync('docs/explore/curriculum-topics.json'))
const members=spec.topics.flatMap(t=>t.members)
assert.equal(new Set(members).size,members.length)
const added=['kaiyodai','tuat','uec','tufs','musabi','ocha']
const selected=ds.filter(d=>added.includes(d.university))
assert.equal(selected.length,65)
for(const t of pool){
 assert(!spec.excludeFromFeed.includes(t.id.split('/')[1]))
 assert.equal(t.depts.length,new Set(t.depts).size)
}
for(const d of selected)assert(pool.some(t=>t.depts.includes(d)),d.department)
for(const t of spec.topics){
 const expected=ds.filter(d=>d.items.some(i=>t.members.includes(i.id)))
 assert.deepEqual(new Set(topics.get(t.id).depts),new Set(expected),t.id)
}
const old={history:[{id:'humanities-general/art-history',like:true},{id:'arts/art-history',like:false}],queue:['arts/art-history','arts/studio-final','arts/design-thinking']}
restoreTopics(old)
assert.deepEqual(old.history,[{id:'topic/art-history',like:true}])
assert.deepEqual(old.queue,['topic/design'])
const reached=new Set()
for(const mode of [1,2,3]){
const data=[]
for(let i=0;i<200;i++){
 run={answers:[],priority:[0,1,2,3,4,5],size:12,history:[]}
 for(let j=5;j>0;j--){const k=rnd(j+1);[run.priority[k],run.priority[j]]=[run.priority[j],run.priority[k]]}
 for(let n=0;n<12;n++){
 prepare();const a=run.draft
 const offset=rnd(4)
 a.pick=n<8?(mode===1?[offset]:mode===2?[offset,(offset+1+rnd(3))%4]:[0,1,2,3]):Array.from({length:5},()=>rnd(3))
 run.answers.push(a);delete run.draft
 }
 if(i===0)for(const a of run.answers.slice(8))a.pick.fill(2)
 if(i===1)for(const a of run.answers.slice(8))a.pick.fill(1)
 const {rate,ratings}=observed(),{ids,reserved}=recommendationPlan()
 const rare=['lead','team','org','grow','idea'].filter(k=>rate[k]>=.75)
 assert.deepEqual([...reserved.values()].sort(),rare.sort())
 const anchors=getType().active.flatMap(s=>{
 const keys=strands[s.i].keys
 return keys.filter(k=>rate[k]===Math.max(...keys.map(j=>rate[j])))
 })
 const prior=new Set()
 for(const [id,k] of reserved){
 const hit=t=>t.strengths.some(j=>anchors.includes(j))
 assert(topics.get(id).strengths.includes(k))
 if(byTrait.get(k).some(t=>!prior.has(t.id)&&hit(t)))assert(hit(topics.get(id)))
 prior.add(id)
 }
 const queue=[]
 for(let n=0;n<Math.min(ids.size,24);n++){
 const id=next(queue)
 assert(id&&!queue.includes(id));queue.push(id);for(const d of topics.get(id).depts)reached.add(d)
 }
 for(const id of reserved.keys())assert(queue.includes(id))
 run.limit=24;run.queue=queue.slice();run.current=queue[2];filterSavedQueue()
 assert.deepEqual(queue,run.queue)
 run.queue=[...ids].filter(id=>!reserved.has(id)).slice(0,24)
 run.current=run.queue[0];const first=run.current
 filterSavedQueue()
 if(first)assert.equal(first,run.current)
 while(slots())run.queue.push(next(run.queue))
 for(const id of reserved.keys())assert(run.queue.includes(id))
 data.push(rare.length)
}
console.log('PASS',mode,data.length,data.reduce((a,b)=>a+b))
}
console.log("Reached",selected.filter(d=>reached.has(d)).length,selected.filter(d=>!reached.has(d)).map(d=>d.department))
assert(selected.every(d=>reached.has(d)))
}
init().then(check).catch(e=>{console.error(e);process.exitCode=1})
`)
