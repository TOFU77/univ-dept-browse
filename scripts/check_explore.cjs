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
const pool=[...topics.values()].filter(t=>!t.hidden&&!aliases.has(t.id))
console.log(routes.length,"originals",pool.length,"topics",cardKeys(routes.map(t=>t.id)).size,"cards",[...traitCounts].map(([k,v])=>k+'='+v).join(' '));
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
assert.deepEqual(old.history,[{id:'humanities-general/art-history',like:true}])
assert.deepEqual(old.queue,['arts/design-thinking'])
assert.equal(pool.length,426)
assert.equal(routes.length,647)
assert.equal(cardKeys(routes.map(t=>t.id)).size,406)
assert.equal(traitCounts.size,28)
assert.deepEqual([...rareTraits],['lead','org','grow','team','idea'])
let restored=0,changed=0
for(const specTopic of spec.topics){
 const parent=topics.get(specTopic.id)
 const missing=new Set()
 for(const source of parent.parts){
   assert(routes.includes(source))
   const view=displayTopic(source)
   assert.equal(view.paths[0],source)
   assert.equal(cardKey(parent.id),cardKey(source.id))
   assert.deepEqual(view.strengths,source.strengths)
   for(const k of source.strengths){
     assert(byTrait.get(k).includes(source))
     if(!parent.strengths.includes(k))missing.add(k)
   }
 }
 if(!specTopic.id.startsWith("topic/medicine-")){
   if(missing.size)changed++
   restored+=missing.size
 }
}
assert.equal(changed,39)
assert.equal(restored,64)
for(const route of routes){
 const [g,k]=route.id.split('/')
 assert.deepEqual(route.strengths,db.glossary[g][k].strengths)
 const card=displayTopic(route)
 assert.equal(card.depts.length,new Set(card.depts).size)
 assert(card.depts.every(d=>d.items.some(p=>cardKey(p.id)===cardKey(route.id))))
}
assert.equal(traitCounts.get('idea'),33)
assert.equal(traitCounts.get('roots'),36)
const legacy={history:[{id:'topic/programming',like:true}],queue:['economics/ict','topic/stats','data-science/stats']}
restoreTopics(legacy)
assert.deepEqual(legacy.queue,['topic/stats'])
assert.equal(legacy.history[0].id,'topic/programming')
assert.equal(spec.displayGroups.length,19)
assert.equal(cardKeys(pool.map(t=>t.id)).size,406)
assert.equal(displayGroups.size,39)
for(const group of spec.displayGroups){
 for(const id of group.members){
   const path=topics.get(id),view=displayTopic(path)
   assert(!path.hidden)
   assert.equal(view.label,group.label)
   assert.equal(topicKey(view.paths[0].id),path.id)
   assert.deepEqual(view.strengths,path.strengths)
   assert.deepEqual(new Set(view.depts),new Set(group.members.flatMap(id=>topics.get(id).depts)))
   assert.equal(view.depts.length,new Set(view.depts).size)
   for(const other of group.members.map(id=>topics.get(id))){
     assert(path.strengths.filter(k=>other.strengths.includes(k)).length>=2)
     assert(view.paths.some(p=>topicKey(p.id)===other.id))
   }
 }
 const [a,b]=group.members
 const saved={history:[{id:b,like:true},{id:a,like:false}],queue:[a,b],current:a}
 restoreTopics(saved)
 assert.deepEqual(saved.history,[{id:b,like:true}])
 assert.equal(saved.queue,undefined)
 const pending={history:[],queue:[a,b],current:b,detours:[a]}
 restoreTopics(pending)
 assert.deepEqual(pending.queue,[b])
 assert.deepEqual(pending.detours,[b])
}
const reached=new Set(),chosenPaths=new Set(),restoredHits=new Set()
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
 if(byTrait.get(k).some(t=>!prior.has(cardKey(t.id))&&hit(t)))assert(hit(topics.get(id)))
 prior.add(cardKey(id))
 }
 const queue=[]
 for(let n=0;n<Math.min(cardKeys(ids).size,24);n++){
 const id=next(queue)
 assert(id&&!cardKeys(queue).has(cardKey(id)))
 queue.push(id);chosenPaths.add(id)
 const parent=topics.get(topicKey(id))
 for(const k of topics.get(id).strengths)if(!parent.strengths.includes(k))restoredHits.add(parent.id+'|'+k)
 for(const d of displayTopic(topics.get(id)).depts)reached.add(d)
 }
 for(const id of reserved.keys())assert(queue.includes(id))
 run.limit=24;run.queue=queue.slice();run.current=queue[2];filterSavedQueue()
 assert.deepEqual(queue,run.queue)
 if(i===0){
   while(remaining().size)run.queue.push(next(run.queue))
   assert.equal(run.queue.length,cardKeys(ids).size)
   assert.equal(cardKeys(run.queue).size,run.queue.length)
 }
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
assert(chosenPaths.has('philosophy-religion/history-of-philosophy'))
assert([...chosenPaths].some(id=>topicKey(id)==='topic/philosophy'))
assert.equal([...restoredHits].filter(k=>!k.startsWith('topic/medicine-')).length,64)
const medicineGroups=spec.topics.filter(t=>t.id.startsWith('topic/medicine-'))
assert.equal(medicineGroups.length,4)
assert.equal(medicineGroups.flatMap(t=>t.members).length,13)
for(const t of medicineGroups){
 assert(t.members.some(id=>chosenPaths.has(id)),t.id)
 for(const id of t.members){
   const source=topics.get(id),view=displayTopic(source)
   assert.equal(cardKey(id),t.id)
   assert.deepEqual(view.strengths,source.strengths)
   assert.equal(view.paths[0],source)
   assert.deepEqual(new Set(view.paths.map(p=>p.id)),new Set(t.members))
 }
}
console.log('Restored combinations seen:',restoredHits.size)
console.log('406 display cards; both philosophy paths reached')
}
init().then(check).catch(e=>{console.error(e);process.exitCode=1})
`)
