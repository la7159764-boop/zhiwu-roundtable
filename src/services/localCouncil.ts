import type { OrchestratorTopology } from '../domain/catalog'
import type { Evidence, InterviewConfig, RoleSnapshot, SessionResult, SessionSnapshot, Turn } from '../domain/interview'
import type { LocalFollowUpOptions, LocalSimulation } from './projects'
import { availability, chooseSpeakers, contextOf, lensOf, perspectives, revisedProfile, type Lens } from './councilProfile'

const nameOf = (role: RoleSnapshot) => role.name.split('·')[0].trim()
const grade = (n: number) => ['大一','大二','大三','大四','研一'][n-1] ?? n + ' 年级'
const excerpt = (s: string, max = 36) => s.length > max ? s.slice(0,max-1) + '…' : s

// Each contribution has its own test for success, a reason to stop and a
// concrete question. An extra speaker must add a different test to the same plan.
const advice = {
  research: {
    position: '先验证一个能被推翻的假设，暂缓整篇论文复现',
    why: '只跑通代码无法判断差异来自方法还是数据。',
    start: '挑一个公开示例，写下原始输入、预期输出和想改变的单个变量',
    verify: '固定其余设置，只改一个变量，写下两次结果及可能的误差来源',
    risk: '若原始运行条件找不到，改用作者公开的最小样例，暂不声称已复现论文',
    trade: '当目标是进组时，我更看重能解释一次失败的记录；若面试临近，先给已有成果补验证，别再另开实验',
    probe: '哪一项观察会让你放弃现在的解释？',
    audit: '把输入、版本和对照结果交给同学，检查他能否独立解释差异',
    handoff: '先让别人复查变量与结论是否对应，再带一个尚未解释的反例询问导师',
    evidence: '能说明变化来自哪个变量',
  },
  engineering: {
    position: '先交付一个别人能运行的用例，冻结其余功能',
    why: '功能清单不能暴露依赖缺失或异常输入。',
    start: '从一个具体输入出发，保留失败日志，补一个先失败再通过的测试',
    verify: '在干净目录执行说明中的命令，对比修复前后的实际输出',
    risk: '若环境搭不起来，先用本地样例替代外部依赖；保留报错，暂不加功能',
    trade: '完整系统展示面广，却难定位问题；能稳定触发一次故障再修复，更适合短时间交付',
    probe: '换台机器只照说明运行，第一处会卡在哪里？',
    audit: '找一个没装过环境的同学照说明试跑，只修复他遇到的首个阻塞点',
    handoff: '把命令、依赖版本和预期输出写进仓库，让接手者不用口头解释就能验证',
    evidence: '同一条命令可重复得到预期结果',
  },
  postgrad: {
    position: '先查最近的资格节点，再决定是否挪用课程时间',
    why: '成果可以补做，错过材料窗口可能无法补交。',
    start: '从本院教务公告找到适用年级、材料清单和最早截止日，记录文件日期与段落',
    verify: '逐项标出已满足、缺材料和需咨询的条件，无法核实的排名线留空',
    risk: '若必交材料与项目冲突，先交材料；没有当年文件就向教务确认，别按往年分数自行淘汰',
    trade: '有明确且不可延期的节点，优先保住资格；没有硬截止时，用一次低成本验证判断方向',
    probe: '最早一个不可延期的节点是什么，哪份材料还缺签字？',
    audit: '把每条资格要求对应到当年文件的具体段落，分清校级要求和院系补充条件',
    handoff: '带着未确认的条款和你的材料清单询问教务，得到答复再调整优先级',
    evidence: '每个硬条件都能回到对应通知或标明待确认',
  },
  career: {
    position: '先准备一段经得起追问的个人贡献，暂停扩充项目',
    why: '面试官能追问的是你做过的选择和证据。',
    start: '对照目标岗位的一项要求，找一条自己负责的提交，写清故障、取舍和结果',
    verify: '录一段简短陈述，再回答“为什么不用另一种做法”，删掉没有日志支撑的数字',
    risk: '若说不清个人贡献，换成一条自己能解释的修改，不把团队业绩写成个人成绩',
    trade: '新项目有展示空间，旧项目有可查的提交记录；面试在即先选能举证的经历',
    probe: '如果面试官要求现场指出你负责的修改，你能打开哪一条记录？',
    audit: '请同学只看简历提一个反例，检查你的解释能否回到具体改动',
    handoff: '把最有证据的一条经历放在简历前面，保留一条未解决的局限供追问',
    evidence: '能指出一项自己负责的选择及其真实结果',
  },
  wellbeing: {
    position: '先把本周任务缩成能结束的一件事，保留休息时间',
    why: '如果计划需要牺牲睡眠才能成立，就应该先缩小范围。',
    start: '列出不能挪动的课程、值班和休息，只圈出一个可以安心开始的时段',
    verify: '结束后记录实际用时和感受，判断明天能否在不压缩休息的情况下重复',
    risk: '若仍感到负担过重，暂停新增任务，向可信任的同伴、辅导员或校内支持服务求助',
    trade: '今天直接加量可能看似更快；我更关心哪些安排明天还能继续',
    probe: '你现在最希望先卸下哪一项负担？',
    audit: '把原计划和实际精力做一次对照，只留下不会挤占休息的部分',
    handoff: '把可以暂停的事项和需要谁协助的事项分开写，和身边的人确认一件',
    evidence: '完成后仍有余力维持课程和休息',
  },
} as const

const phases = [
  ['方向选择', 'position', '在我的条件下，哪件事值得先做？'],
  ['本周安排', 'start', '这周具体先做什么？'],
  ['路线比较', 'trade', '如果只能保住一个成果，该舍弃什么？'],
  ['风险检查', 'risk', '遇到什么信号就应该停下来？'],
  ['验收方式', 'verify', '怎样区分真的做好了和只是在忙？'],
  ['外部复核', 'audit', '谁能独立检查我的结果，应该看什么？'],
  ['下一步', 'handoff', '拿到结果后，我该带着什么去找谁？'],
  ['决策复盘', 'probe', '还有什么问题没确认，会改变最终决定？'],
] as const

function primaryLens(config: InterviewConfig): Lens {
  const ctx = contextOf(config)
  const focus = ctx.due ?? config.goal
  if (perspectives.career.signal.test(focus)) return 'career'
  if (perspectives.postgrad.signal.test(focus)) return 'postgrad'
  if (ctx.distressed && !ctx.due) return 'wellbeing'
  if (perspectives.research.signal.test(focus) && !/工程|项目|开发/.test(focus)) return 'research'
  return config.weeklyHours <= 4 || ctx.existing || !perspectives.research.signal.test(focus) ? 'engineering' : 'research'
}

function directiveFor(prompt: string, explicit?: string) {
  if (explicit === 'compare') return 2
  if (explicit === 'risk_check') return 3
  if (explicit === 'weekly_plan' || /安排|清单|排班|排期|时间表|小时|周末/.test(prompt)) return 1
  if (/风险|避坑|止损/.test(prompt)) return 3
  if (/取舍|比较|对比|二选一/.test(prompt)) return 2
  if (/验收|检查|量化/.test(prompt)) return 4
  return 0
}

function planFor(config: InterviewConfig, key: Lens) {
  const ctx = contextOf(config)
  const item = advice[key]
  const total = Math.floor(60 * config.weeklyHours)
  const work = Math.ceil(total * (key === 'research' ? .6 : key === 'postgrad' ? .4 : .5))
  const check = total - work
  const first = key === 'career' && !ctx.existing ? '从一份课程作业中找出一处自己解决的问题，写清改动前后有何不同'
    : key === 'engineering' && ctx.due?.includes('面试') ? '从旧项目找一次真实失败，保留改动前后的测试和日志'
    : key === 'research' && ctx.availability === '仅工作日' ? '挑能在课间核对的公开样例，标出输入和预期输出，暂缓长时间训练'
    : item.start
  const unavailable = config.constraints?.includes('暂无可用时间')
  const time = unavailable ? '本周没有可用时间，暂不排期' : ctx.availability === '时段冲突，先确认' ? '先确认一个可用时段，暂不排期' :
    ctx.availability + '，共 ' + total + ' 分钟'
  const tasks = unavailable ? [] : ctx.availability === '时段冲突，先确认'
    ? ['工作日和周末都受限，请先确认能保留的时段。']
    : [work + ' 分钟：' + first, check + ' 分钟：' + item.verify]
  return { time, tasks, first, work, check, item }
}

function draft(config: InterviewConfig, key: Lens, phase: number, prompt: string,
  order: number, lead: Lens, previous?: Turn, parallel = false) {
  const ctx = contextOf(config)
  const a = advice[key]
  const plan = planFor(config, lead)
  const [topic, field] = phases[phase]
  const subject = excerpt(ctx.subject, 16)
  const focus = excerpt((ctx.due ?? config.goal).replace(/[。？]$/, ''), 30)
  const unavailable = config.constraints?.includes('暂无可用时间')
  const headline = unavailable ? '本周先暂停，恢复时间确认后再排期' : ctx.availability === '时段冲突，先确认' ? '可用时段互相冲突，请先确认能保留的时间。'
    : phase === 1 ? (order === 0 ? plan.time + '，先' + plan.first : a.verify) : a[field]
  const claim = order === 0 ? '先看「' + focus + '」。' :
    parallel ? '独立核验「' + focus + '」。' : '上一项看' + perspectives[lead].label + '，我补查' + perspectives[key].label + '。'
  const link = previous && !parallel && order > 0 ?
    '在' + perspectives[lead].label + '之外，我会再检查' + perspectives[key].label + '。' : claim
  const boundary = ctx.availability === '时段冲突，先确认'
    ? '当前可用时段互相冲突。请先说清哪天可用，暂不排任务。'
    : order === 0 ? '本周' + plan.time + '。' : '复用同一份成果，不另占时间。'
  const specific = ctx.due ? ctx.due + '之前，只保留能直接支撑它的材料。' :
    '从「' + subject + '」取材，' + (config.grade <= 2 ? '先做小样再决定要不要长期投入。' : '先查不可延期的节点，再调配精力。')
  const checks = {
    position: a.why + specific + a.probe,
    start: order === 0 ? plan.tasks.join('；') + '。' : '只在第二步检查：' + a.evidence + '。' + a.risk + '。',
    trade: '对你而言，' + specific + '判断凭据是' + a.evidence + '。' + a.probe,
    risk: '保留「' + subject + '」的现有记录，' + a.why + '下次检查：' + a.evidence + '。',
    verify: '以「' + subject + '」为例，验收要求是' + a.evidence + '。做不到时，' + a.risk + '。',
    audit: '在「' + subject + '」上，先让对方独立看证据，再听你的解释。' + a.probe,
    handoff: '交给对方之前，确认' + a.evidence + '。' + a.why,
    probe: '我的判断依据是' + a.evidence + '。' + a.risk + '。',
  }
  const question = prompt && !/小时|时间|周末|安排|清单/.test(prompt) ? '关于「' + excerpt(prompt, 22) + '」，' : ''
  const answer = unavailable ? headline + '。之前的' + perspectives[key].artifact + '可以等到下周再评估。什么时候能重新安排时间？' :
    ctx.availability === '时段冲突，先确认' ? boundary + a.probe :
    phase === 1 && order === 0 ? boundary + checks.start + '验收标准：' + a.evidence + '。' :
    question + headline + (headline.endsWith('？') ? '' : '。') + link + boundary + checks[field]
  return { topic: perspectives[key].label + ' · ' + topic, text: answer, headline }
}

export function buildResultFromTurns(id: string, config: InterviewConfig, roles: RoleSnapshot[], turns: Turn[],
  evidence: Evidence[]): SessionResult {
  const teachers = roles.filter(r => r.type === 'teacher')
  const revision = turns.reduce((latest,t,i) => t.isSupplement && t.stateChanges.length ? i : latest, -1)
  const current = turns.slice(Math.max(0, revision))
  const active = current.filter(t => teachers.some(r => r.id === t.roleId))
  const lead = active.find(t => t.topic.endsWith('本周安排') && t.text.includes('分钟：')) ?? active[0]
  const leader = teachers.find(r => r.id === lead?.roleId)
  const plan = planFor(config, leader ? lensOf(leader) : primaryLens(config))
  const openQuestions = turns.at(-1)?.progressAfter.openQuestions ?? []
  const unavailable = config.constraints?.includes('暂无可用时间')
  const conditions = unavailable ? [config.major, '暂无可用时间'] : [config.major + ' · 每周 ' + config.weeklyHours + ' 小时', availability(config)]
  const recommendations = teachers.flatMap(role => {
    const items = active.filter(t => t.roleId === role.id)
    const chosen = [...new Set([items.find(t => /本周安排/.test(t.topic)), items.at(-1)])]
    return chosen.filter((t): t is Turn => Boolean(t)).map(turn => ({
      id: id + '-rec-' + turn.id, roleId: role.id, turnId: turn.id, text: turn.text,
      headline: turn.headline, kind: 'role_opinion' as const, conditions,
      evidenceIds: turn.decision.evidenceIds, pendingChecks: openQuestions.slice(0,1),
    }))
  })
  return {
    sessionId: id, recommendations, openQuestions, evidenceIndex: evidence,
    effectiveConstraints: { weeklyHours: unavailable ? 0 : config.weeklyHours, goal: config.goal,
      hoursOverridden: turns.some(t => t.stateChanges.some(c => c.field === '每周时间')), extraConstraints: config.constraints },
    reportSummary: {
      coreThesis: unavailable ? '本周暂停原计划。先确认新的可用时段，再决定保留哪项任务。' : leader ? nameOf(leader) + '建议：' + plan.item.position + '。' + plan.time + '。' :
        '目前只有学生陈述，尚未形成导师意见。',
      keyActions: leader ? plan.tasks : [], riskAlerts: leader && !unavailable ? [plan.item.risk] : [],
      verifiedEvidenceCount: 0, pendingEvidenceCount: 0,
    },
  }
}

export function buildLocalSimulation(id: string, title: string, config: InterviewConfig, roles: RoleSnapshot[],
  topology: OrchestratorTopology = 'supervisor', prior?: { sim: LocalSimulation; message: string; options?: LocalFollowUpOptions }): LocalSimulation {
  const student = roles.find(r => r.type === 'student')!
  const teachers = roles.filter(r => r.type === 'teacher')
  const prev = prior?.sim.snapshots[prior.sim.frame]
  const snapshots = prior ? prior.sim.snapshots.slice(0, prior.sim.frame + 1) : []
  const turns = [...(prev?.turns ?? [])]
  const prompt = prior?.message ?? ''
  const base = prev?.config ?? config
  const revision = revisedProfile(base, prompt)
  config = { ...revision.updated, maxTurns: Math.min(8, Math.max(2, base.maxTurns)) }
  if (title === base.goal.trim().slice(0,24)) title = config.goal.trim().slice(0,24)
  const ctx = contextOf(config)
  const topics = new Set(prev?.progress.coveredTopics ?? [])
  const evidence = [...(prior?.sim.evidence ?? [])].filter(e => turns.some(t =>
    t.decision.evidenceIds.includes(e.id) || t.stateChanges.some(c => c.evidenceIds.includes(e.id)) ||
    (e.provenance === 'student' && e.id === 'profile-' + t.seq)))
  const firstRound = prev?.progress.currentRound || 1
  const startFrame = snapshots.length
  let frame = startFrame
  const tag = '命中画像【' + grade(config.grade) + '·' + config.major + '·每周' + (config.constraints?.includes('暂无可用时间') ? 0 : config.weeklyHours) + '小时·' + ctx.availability + '】'
  let version = prev?.version ?? 1
  const changes = revision.changes
  const changedText = changes.map(c => c.field + ' ' + c.before + ' → ' + c.after).join('；')
  const sourceId = 'profile-' + (turns.length + 1)
  const origin = 't' + (turns.length + 1)
  const opening = prompt || '我是' + grade(config.grade) + config.major + '学生，每周可用 ' + config.weeklyHours + ' 小时。' +
    [config.background, config.constraints?.join('；'), config.goal].filter(Boolean).join('。').replace(/[。]+/g, '。')
  evidence.push({id:sourceId, status:'available', exportStatus:'available', provenance:'student',
    label:prompt ? '学生补充条件' : '学生开场自述', locator:'第 ' + firstRound + ' 轮 · ' + origin, excerpt:opening})
  // Cite the latest declaration for each changed condition. Preserve older statements
  // in the transcript, without attaching superseded budgets to new recommendations.
  const basis = new Map<string,string>()
  for (const t of turns) {
    if (t.roleId !== student.id) continue
    for (const c of t.stateChanges) if (c.evidenceIds[0]) basis.set(c.field, c.evidenceIds[0])
  }
  for (const c of changes) basis.set(c.field, sourceId)
  const sources = [...new Set([sourceId, ...basis.values()])]

  function add(role: RoleSnapshot, round: number, complete: number, topic: string, text: string,
    action: Turn['decision']['action'], reason: string, extra: Partial<Turn> = {}) {
    const seq = turns.length + 1
    topics.add(topic)
    const question = role.type === 'teacher' ? advice[lensOf(role)].probe : '需核实的外部条件有哪些？'
    const progress = {currentTopic: topic, coveredTopics: [...topics], openQuestions: [question],
      currentRound: round, completedRounds: complete, remainingTurns: config.maxTurns - complete}
    const turn: Turn = {id: 't' + seq, seq, round, roleId: role.id, text, topic, progressAfter: progress,
      decision: {action, reason: tag + '；' + reason, evidenceIds: role.type === 'teacher' ? sources : []},
      stateChanges: [], ...extra}
    turns.push(turn)
    const done = complete === config.maxTurns
    snapshots.push({schemaVersion:'1.0',id,title,mode:'replay',status:done?'completed':'running',version:++version,
      stage:done?'done':'turn',config,roles,progress,turns:[...turns],endReason:done?'turn_limit':null,failure:null})
    return turn
  }

  const extension = prev?.status === 'completed'
  for (let round=firstRound; round <= (extension ? firstRound : config.maxTurns); round++) {
    const supplement = Boolean(prior && round === firstRound)
    let phase = supplement ? directiveFor(prompt,prior?.options?.directive)
      : round === config.maxTurns && round > 2 ? 7 : round-1
    // A follow-up can already have settled the next scheduled topic. Continue
    // with a new question instead of replaying that same plan as a fresh answer.
    if (round !== firstRound && prior && turns.some(t =>
      t.round === firstRound && t.topic.endsWith(' · ' + phases[phase][0]))) {
      const next = phases.findIndex(([label],i) => i > 0 && i < 7 &&
        !turns.some(t => t.topic.endsWith(' · ' + label)) && i >= config.maxTurns - 1)
      if (next > 0) phase = next
    }
    const phaseName = phases[phase][0]
    const current = round === firstRound
    const previous = turns.at(-1)
    const previousRole = teachers.find(t => t.id === previous?.roleId)
    const question = current ? opening : (previousRole ? '刚才' + nameOf(previousRole) + '提到' + perspectives[lensOf(previousRole)].label + '，' : '') + phases[phase][2]
    const before = supplement ? prev!.progress.completedRounds ?? round-1 : round-1
    const ask = add(student, round, before, supplement ? '轮中补充' : phaseName, question,
      supplement ? 'supplement' : round === 1 ? 'open' : 'ask',
      changedText || (current ? '学生说明本场目标与条件' : '模拟追问：核实' + phaseName), {
        isSupplement: supplement,
        headline: changedText || (current ? config.goal : phases[phase][2]),
        stateChanges: current ? changes.map(c=>({...c,roleId:student.id,basisTurnId:origin,evidenceIds:[sourceId]})) : [],
      })
    const explicit = prior?.options?.targetRoleId ?? teachers.find(r => prompt.includes('@' + nameOf(r)))?.id
    const {chosen,skipped} = chooseSpeakers(config, teachers, turns, current ? prompt || config.goal : phases[phase][2],
      topology, supplement ? explicit : undefined)
    const main = chosen[0].key
    const skip = skipped.length ? '；本轮评估暂不发言：' + skipped.join('、') : ''
    const wave = topology === 'parallel_fanout'
    let last = ask
    chosen.forEach(({role,key,reason},index) => {
      const reply = draft(config,key,phase,supplement ? prompt : '',index,main,last,wave)
      if (turns.some(t => t.roleId === role.id && t.text === reply.text)) {
        const probe = advice[key]
        reply.headline = '这点已有建议，先核对执行结果'
        reply.text = '不再重复排期。' + probe.probe + '请带回' + perspectives[key].artifact +
          '，只检查一项：' + probe.evidence + '。目前缺少实际结果，先不追加任务。'
      }
      const target = wave ? ask : last
      const completed = index === chosen.length-1 ? round : before
      const rationale = '发言评估通过：' + reason + '，需判断' + perspectives[key].label + skip
      last = add(role,round,completed,reply.topic,reply.text,
        key === 'wellbeing' ? 'switch_topic' : 'supplement',rationale,{
          headline: reply.headline, replyToTurnId:target.id, replyToRoleId:target.roleId,
          interactionEdge:{fromRoleId:role.id,toRoleId:target.roleId,relation:wave?'独立评估':index?'补充核验':'回答'},
          emotion:{level:ctx.distressed?'negative':'neutral',label:ctx.distressed?'缓和':'专注'},
          thinkingSummary: (supplement && changedText ? changedText + '。' : '') + reason + '，核验' + perspectives[key].label,
        })
    })
    if (current && supplement) frame = snapshots.length-1
  }
  if (extension) {
    Object.assign(snapshots[frame], {status:'completed',stage:'done',endReason:prev.endReason})
  }
  return {id,title,frame,topology,snapshots,evidence,result:buildResultFromTurns(id,config,roles,turns,evidence)}
}
