import assert from 'node:assert/strict'
import { after, test } from 'node:test'
import { createServer } from 'vite'

const vite = await createServer({
  server: { middlewareMode: true, watch: null, hmr: false },
  define: { localStorage: 'undefined' }, optimizeDeps: { noDiscovery: true },
})
after(() => vite.close())
const p = await vite.ssrLoadModule('/src/services/projects.ts')
const f = await vite.ssrLoadModule('/src/services/feedback.ts')
const { recommendTeachers, STUDENT_PERSONAS } = await vite.ssrLoadModule('/src/services/personas.ts')
const { availability, revisedProfile } = await vite.ssrLoadModule('/src/services/councilProfile.ts')
const { replayCases, getReplayExport, jumpReplayToFrame } = await vite.ssrLoadModule('/src/services/replay.ts')
const { speechStyle } = await vite.ssrLoadModule('/src/services/tts.ts')
const { evidenceLabel } = await vite.ssrLoadModule('/src/services/evidenceLabels.ts')
const { readSnapshot } = await vite.ssrLoadModule('/src/domain/validateInterview.ts')
const ids = ['stu-default','teacher-research','teacher-engineering','teacher-postgrad','teacher-career']
const base = { major: '软件工程', grade: 2, weeklyHours: 8, maxTurns: 6,
  background: '独立做过课程项目，没有论文经验。', goal: '科研复现与工程实践如何取舍？',
  courses: ['数据结构'], constraints:['周末有一整天可用，周中只有零散时间'] }
const make = (update = {}, topology = 'supervisor', order = ids) => {
  const id = p.createLocalProject({...base,...update},order,undefined,undefined,topology)
  return p.getLocalSimulation(id)
}
const turns = sim => sim.snapshots.at(-1).turns
const teachers = sim => turns(sim).filter(t => t.roleId !== ids[0])
const first = sim => teachers(sim).filter(t => t.round === 1)
const roles = list => list.map(x => x.roleId)

test('换座次保持议题优先，换目标或情绪调整发言人',()=>{
  assert.deepEqual(roles(first(make())),roles(first(make({},'supervisor',[ids[0],...ids.slice(1).reverse()]))))
  assert.equal(first(make({goal:'只准备下周的前端实习面试，怎么讲课程项目？'}))[0].roleId,'teacher-career')
  assert.equal(first(make({goal:'我最近非常焦虑失眠，如何继续做科研？'},'supervisor',[...ids,'T10_wellbeing']))[0].roleId,'T10_wellbeing')
  assert.equal(teachers(make()).length,new Set(teachers(make()).map(t=>t.text)).size)
})

test('选人、并行独立答复、接棒与主持模式能改变执行',()=>{
  const all = {goal:'科研、工程开发、保研与求职的取舍'}
  assert.equal(first(make(all,'selector')).length,1)
  const parallel = first(make(all,'parallel_fanout'))
  assert.equal(parallel.length,3)
  assert.ok(parallel.every(t=>t.replyToRoleId===ids[0]))
  const coordinated = first(make(all))
  assert.equal(coordinated[1].replyToRoleId,coordinated[0].roleId)
  assert.notDeepEqual(roles(teachers(make(all,'swarm'))),roles(teachers(make(all))))
})

test('改预算后保留已确认原话，重新安排剩余发言、导出和结案',()=>{
  const sim = make()
  p.advanceLocalSimulation(sim.id)
  const prefix = JSON.stringify(sim.snapshots[1].turns)
  const old = turns(sim).slice(2)
  p.appendLocalFollowUp(sim.id,'原来每周八小时，现在只有两小时，周末必须值班，请重新排期。',{directive:'weekly_plan'})
  const snap = p.getLocalSnapshot(sim.id)
  assert.equal(snap.config.weeklyHours,2)
  assert.equal(availability(snap.config),'仅工作日')
  assert.equal(JSON.stringify(snap.turns.slice(0,2)),prefix)
  assert.equal(snap.turns[2].stateChanges[0].before,'8 小时')
  assert.ok(snap.turns[3].text.includes('120 分钟'))
  assert.ok(!turns(sim).slice(3).some(t=>/每周\s*8\s*小时|周末集中/.test(t.text)))
  assert.ok(turns(sim).slice(snap.turns.length).some((t,i)=>t.text!==old[i]?.text))
  for (const s of sim.snapshots) readSnapshot(s,'replay',sim.id)
  const total=sim.result.reportSummary.keyActions.reduce((a,s)=>a+parseInt(s),0)
  assert.equal(total,120)
  assert.ok(sim.result.recommendations.every(r=>Number(r.turnId.slice(1))>3))
  p.completeLocalProject(sim.id)
  const file = p.getLocalExport(sim.id)
  assert.equal(file.result.effectiveConstraints.weeklyHours,2)
  assert.ok(file.evidence.every(e=>e.provenance==='student'&&!e.sourceUrl))
  p.appendLocalFollowUp(sim.id,'@周教授 有哪些验收标准？',{targetRoleId:'teacher-research'})
  assert.equal(p.getLocalExport(sim.id).turns.at(-1).roleId,'teacher-research')
})

test('换时段、截止日和已有成果能改变方案，假设与事件时长不覆盖周预算',()=>{
  const blocked = make({constraints:['周六周日全天值班，完全不可用，只能在工作日投入。']})
  assert.match(first(blocked)[0].text,/仅工作日/)
  assert.notEqual(first(blocked)[0].text, first(make())[0].text)
  assert.equal(revisedProfile(base,'如果每周只有两小时，周末值班怎么办？').changes.length,0)
  assert.equal(revisedProfile(base,'面试持续两小时').updated.weeklyHours,8)
  assert.equal(revisedProfile(base,'每周只能用三小时').updated.weeklyHours,3)
  const r = revisedProfile(base,'下周面试，我已完成代码测试。')
  assert.ok(r.changes.some(c=>c.field==='最近节点'))
  assert.ok(r.changes.some(c=>c.field==='已有成果'))
})

test('三类追问每位教师有不同的检查标准，点名只答一次',()=>{
  for (const directive of ['weekly_plan','risk_check','compare']){
    const m=make()
    p.appendLocalFollowUp(m.id,'请结合我的条件补充。',{directive})
    const replies = p.getLocalSnapshot(m.id).turns.slice(2)
    assert.equal(replies.length,2)
    assert.notEqual(replies[0].headline,replies[1].headline)
    assert.ok(!replies[1].text.endsWith(replies[0].text))
  }
})

test('推荐分不强制第一名固定为 96%，示例资料不冒充检索原文',()=>{
  const ranks=STUDENT_PERSONAS.map(s=>recommendTeachers({...s,goal:s.confusion},p.defaultLocalCatalog.roles)[0].matchPercent)
  assert.ok(new Set(ranks).size>1)
  for(const item of replayCases){
    jumpReplayToFrame(item,item.snapshots.length-1)
    const file=getReplayExport(item)
    assert.ok(file.evidence.every(e=>e.provenance==='example'))
    assert.ok(file.result.recommendations.every(r=>r.kind!=='fact'))
    assert.ok(file.evidence.filter(e=>e.status==='available').every(e=>evidenceLabel(e)==='演示材料'))
  }
})

test('未打分与点赞均不计为评测；不同角色和情绪改变语音参数',()=>{
  const record={sessionKey:'local:test',mode:'local',projectTitle:'测试',tags:[],comment:'',ratings:{}}
  assert.throws(()=>f.saveSessionFeedback(record),RangeError)
  f.toggleTurnReaction(record.sessionKey,'t1','helpful')
  assert.equal(f.getFeedbackSummaryStats().totalSubmissions,0)
  f.saveSessionFeedback({...record,ratings:Object.fromEntries(f.FEEDBACK_DIMENSIONS.map(d=>[d.key,3]))})
  assert.equal(f.getFeedbackSummaryStats().overallAverage,3)
  assert.notDeepEqual(speechStyle('teacher-research'),speechStyle('teacher-engineering'))
  assert.ok(speechStyle('teacher-research',{level:'negative'}).rate<speechStyle('teacher-research').rate)
})

test('追问后只引用仍生效的条件，自动标题随时间变化，保留自定义标题',()=>{
  const sim = make({goal:'每周只有 8 小时，先科研还是工程？'})
  p.advanceLocalSimulation(sim.id)
  p.appendLocalFollowUp(sim.id,'现在只剩工作日两个晚上，各一小时。请排期。')
  const snap = p.getLocalSnapshot(sim.id)
  assert.equal(snap.config.weeklyHours,2)
  assert.ok(snap.turns.at(-1).decision.evidenceIds.every(id=>id==='profile-3'))
  assert.match(sim.title,/2 小时/)
  p.renameProject('local',sim.id,'自己的标题')
  p.appendLocalFollowUp(sim.id,'这周只有零小时。')
  assert.equal(sim.title,'自己的标题')
  assert.deepEqual([...sim.result.reportSummary.keyActions],[])
  assert.equal(sim.result.effectiveConstraints.weeklyHours,0)
  p.appendLocalFollowUp(sim.id,'现在每周有3小时，请重新排期。')
  assert.equal(sim.result.effectiveConstraints.weeklyHours,3)
  assert.equal(sim.result.reportSummary.keyActions.reduce((a,s)=>a+parseInt(s),0),180)
})
