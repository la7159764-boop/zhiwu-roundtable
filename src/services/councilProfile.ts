import type { InterviewConfig, RoleSnapshot, Turn } from '../domain/interview'
import { getRoleTheme } from './roleTheme'
import type { OrchestratorTopology } from '../domain/catalog'

const numerals = '零一二三四五六七八九'
function hours(value: string) {
  if (/^\d/.test(value)) return Number(value)
  const number = value.replace(/两/g, '二')
  if (!number.includes('十')) return numerals.indexOf(number)
  const [tens, units] = number.split('十')
  return (tens ? numerals.indexOf(tens) : 1) * 10 + (units ? numerals.indexOf(units) : 0)
}

const weekendOff = /(?:周末|周六(?:和|、)?周日|周六日|双休)[^，。；！？]{0,12}(?:值班|加班|没(?:有)?(?:空|时间)|不(?:能|可|行|安排)|无(?:空|法|时间)|上班|排满)|只能(?:在)?(?:周中|工作日)|(?:避开|取消|不要安排在)周末/
const weekdayOff = /(?:工作日|周中)[^，。；！？]{0,8}(?:没空|不可用|上班没时间|无法安排)|只(?:能|有)(?:在)?周末/
const deadline = /(今天|今晚|明天|后天|本周|这周|下周|\d+天后|\d+月\d+日)[^。？！；，]{0,14}(面试|答辩|考试|交材料|截止|投递|笔试|提交|机试)/
const newPriority = /现在(?:只|改|先)|改为|改成|不再|优先|转向|只准备|先保|先做/
const pressure = /焦虑|失眠|崩溃|压力大|撑不住|内耗/
const amount = /(\d+(?:\.\d+)?|[零一二两三四五六七八九十]{1,3})\s*(?:个)?(?:小时|[hH](?![a-z]))/g

export function revisedProfile(config: InterviewConfig, message: string) {
  const updated = { ...config }
  const changes: Array<{ field: string; before: string; after: string }> = []
  message = message.split(/[。；！？]/).filter(part => !/如果|假如|假设/.test(part)).join('；')
  const evenings = message.match(/(?:这周|本周|每周|只剩|只有|只能).{0,10}?([一二两三四五六七])个?晚上[，, ]*各\s*([一二两三四五六七八九\d]+)\s*个?小时/)
  if (evenings) message += '；每周' + hours(evenings[1]) * hours(evenings[2]) + '小时'
  const conditions = new Set(config.constraints ?? [])
  const change = (field: string, before: string, after: string) => {
    if (before !== after) changes.push({ field, before, after })
  }
  // Only explicit weekly totals or a stated change can replace the budget.
  // "面试持续两小时" and hypothetical questions are not availability changes.
  for (const clause of message.split(/[，。；！？,;?！]/)) {
    if (/如果|假如|假设|原来|之前|以前/.test(clause) && !/现在|目前|改为|改成/.test(clause)) continue
    for (const m of clause.matchAll(amount)) {
      const prefix = clause.slice(0, m.index)
      if (!/(?:每周|一周|本周|这周|周预算|现在|目前|改为|改成|降到|缩到|只剩|还有|仅剩)(?:可用|只能|只有|只剩|只用|仅有|仅剩|还能|可以|大约|能|投入|安排|有|用|留出|总共|共|剩下|剩|时间|预算|为|是|最多|从|到|\s)*$/.test(prefix)) continue
      const value = hours(m[1])
      if (value === 0) conditions.add('暂无可用时间')
      if (value > 0 && value <= 40) {
        conditions.delete('暂无可用时间')
        updated.weeklyHours = value
      }
    }
  }
  const oldTime = config.constraints?.includes('暂无可用时间') ? 0 : config.weeklyHours
  const newTime = conditions.has('暂无可用时间') ? 0 : updated.weeklyHours
  change('每周时间', oldTime + ' 小时', newTime + ' 小时')
  const old = availability(config)
  if (conditions.has('暂无可用时间') && !config.constraints?.includes('暂无可用时间')) {
    change('可用时段',old,'暂无可用时间')
  }
  if (weekendOff.test(message) || weekdayOff.test(message) || /周末(?:现在|恢复|又)?(?:可以|可用|有空|空出)/.test(message)) {
    for (const item of conditions) {
      if (/周末|工作日|周中|双休/.test(item)) conditions.delete(item)
    }
    if (weekendOff.test(message)) conditions.add('周末不可用')
    if (weekdayOff.test(message)) conditions.add('工作日不可用')
    if (!weekendOff.test(message) && !weekdayOff.test(message)) conditions.add('周末可用')
    updated.constraints = [...conditions]
    change('可用时段', old, availability(updated))
  }
  const due = message.match(deadline)?.[0]
  if (due) {
    const was = [...conditions].find(x => x.startsWith('最近节点：'))
    if (was) conditions.delete(was)
    conditions.add('最近节点：' + due)
    change('最近节点', was?.slice(5) ?? '未确认', due)
  }
  if (newPriority.test(message) && /科研|复现|面试|升学|考研|保研|就业|实习|开发|工程|论文/.test(message)) {
    const priority = message.split(/[，。；]/).filter(x => newPriority.test(x) && /科研|复现|面试|升学|考研|保研|就业|实习|开发|工程|论文/.test(x)).at(-1)
    if (priority && !/如果|假设/.test(priority)) {
      updated.goal = priority.trim()
      change('当前目标', config.goal, updated.goal)
    }
  }
  if (pressure.test(message) && !conditions.has('希望先减轻压力')) {
    conditions.add('希望先减轻压力')
    change('学习节奏','常规','先减负')
  }
  if (/已经|已完成|已有|做过|做完|跑通了|拿到了/.test(message) && /项目|简历|复现|代码|论文|实验|测试/.test(message)) {
    const outcome = message.split(/[。；]/).find(x => /已经|已完成|已有|做过|做完|跑通了|拿到了/.test(x))!
    const item = '已有成果：' + outcome.slice(0, 80)
    if (!conditions.has(item)) change('已有成果', '待确认', item.slice(5))
    for (const oldItem of conditions) if (oldItem.startsWith('已有成果：')) conditions.delete(oldItem)
    conditions.add(item)
  }
  if (oldTime !== newTime) {
    for (const item of conditions) if (/每周.{0,8}(小时|h)/i.test(item)) conditions.delete(item)
    updated.goal = updated.goal.replace(/每周(?:只有|仅|可用|有|可投入|大约)?\s*(?:\d+(?:\.\d+)?|[一二两三四五六七八九十]+)\s*(?:个)?(?:小时|h)/gi, '每周 ' + newTime + ' 小时')
  }
  updated.constraints = [...conditions]
  return { updated, changes }
}

export function availability(config: InterviewConfig) {
  const explicit = (config.constraints ?? []).join('；')
  if (explicit.includes('暂无可用时间')) return '时段冲突，先确认'
  const text = /周末不可用|工作日不可用|周末可用/.test(explicit) ? explicit :
    [config.background, config.goal, explicit].join('；')
  if (weekendOff.test(text) && weekdayOff.test(text)) return '时段冲突，先确认'
  if (weekendOff.test(text)) return '仅工作日'
  if (weekdayOff.test(text)) return '仅周末'
  return /零散|碎片|每次|分散/.test(text) ? '分段完成' : '时段自选'
}

export const perspectives = {
  research: { label: '实验可信度', signal: /科研|论文|研究|实验|复现|实验室|课题|读博|进组|基线/, artifact: '一张实验对照表' },
  engineering: { label: '可交付性', signal: /工程|开发|编程|代码|调试|测试|系统|项目|应用|前端|后端|作品|开源/, artifact: '一个可运行的最小用例' },
  postgrad: { label: '升学窗口', signal: /考研|保研|升学|推免|夏令营|院校|绩点|专业课|排名|学分|研究生/, artifact: '一份带出处的节点表' },
  career: { label: '岗位验证', signal: /简历|投递|面试|实习|求职|秋招|春招|工作机会|就业|岗位|招聘/, artifact: '一份能追问的项目陈述' },
  wellbeing: { label: '可持续性', signal: pressure, artifact: '一条可承受的任务边界' },
}
export type Lens = keyof typeof perspectives

export function lensOf(role: RoleSnapshot): Lens {
  if (/wellbeing|身心|心态/.test(role.id + role.expertise)) return 'wellbeing'
  if (/career|interview/.test(role.id)) return 'career'
  if (/postgrad|recommendation|exam|positioning/.test(role.id)) return 'postgrad'
  if (/research|advisor|phd|^res$/.test(role.id)) return 'research'
  if (/engineering|^eng$/.test(role.id)) return 'engineering'
  return (Object.keys(perspectives) as Lens[]).find(key => perspectives[key].signal.test(role.expertise)) ?? 'engineering'
}

export function contextOf(config: InterviewConfig) {
  const constraints = (config.constraints ?? []).join('；')
  const signal = [config.goal, constraints, config.background].join('；')
  const due = config.constraints?.find(c => c.startsWith('最近节点：'))?.slice(5) ?? signal.match(deadline)?.[0]
  const work = config.constraints?.find(c => c.startsWith('已有成果：'))?.slice(5)
  const existing = work ?? (/(?:做过|有.{0,8}项目|项目经验)/.test(config.background ?? '') &&
    !/没有.{0,6}项目|没做过|无项目/.test(config.background ?? '') ? '已有课程项目' : undefined)
  return {
    signal, due, existing, availability: availability(config),
    distressed: pressure.test(signal) || signal.includes('希望先减轻压力'),
    subject: existing || config.courses?.[0] || config.major,
    deadline: due ? '临近' + due : config.grade >= 3 ? '临近升学或求职决策' : '先低成本试错',
  }
}

export function chooseSpeakers(config: InterviewConfig, teachers: RoleSnapshot[], turns: Turn[],
  prompt: string, topology: OrchestratorTopology, target?: string) {
  const ctx = contextOf(config)
  const last = turns.filter(t => teachers.some(teacher => teacher.id === t.roleId)).at(-1)
  // A handoff names a complementary check on the preceding contribution.
  const relay: Record<Lens, Lens> = { research: 'engineering', engineering: 'career',
    career: 'postgrad', postgrad: 'research', wellbeing: 'engineering' }
  const previousSpeaker = teachers.find(t => t.id === last?.roleId)
  const handoff = topology === 'swarm' && previousSpeaker ? relay[lensOf(previousSpeaker)] : undefined
  const review = teachers.map(role => {
    const key = lensOf(role)
    const lens = perspectives[key]
    const keyword = getRoleTheme(role.id, role.name, role.expertise).keywords.find(k => k.length > 1 && prompt.includes(k))
    const urgent = key === 'wellbeing' && ctx.distressed && (pressure.test(prompt) || !turns.some(t => t.roleId === role.id))
    const match = prompt.match(lens.signal)?.[0] ?? keyword
    const goal = config.goal.match(lens.signal)?.[0]
    const timing = ctx.due?.match(/面试|答辩|考试|交材料|截止|投递|笔试|提交|机试/)?.[0]
    const ownsDeadline = timing && (key === 'career' ? /面试|投递|笔试|机试/.test(timing) :
      key === 'postgrad' ? /交材料|考试|截止/.test(timing) : key === 'engineering' && /答辩|提交/.test(timing))
    const count = turns.filter(t => t.roleId === role.id).length
    const fit = (match ? 10 : 0) + (goal ? 6 : 0) + (ownsDeadline ? 14 : 0) + (lens.signal.test(ctx.signal) ? 2 : 0)
      + (key === 'engineering' && (ctx.existing || config.weeklyHours <= 4) ? 3 : 0)
      + (key === 'postgrad' && config.grade >= 3 && goal ? 2 : 0)
      + (urgent ? 40 : 0) + (role.id === target ? 100 : 0)
    const previous = last?.roleId === role.id
    const score = fit - Math.min(5, count) - (previous && topology === 'selector' ? 12 : 0)
      + (key === handoff && fit > 0 ? 8 : 0)
    const reason = role.id === target ? '学生点名' : urgent ? '压力信号优先' : ownsDeadline ? '近期节点涉及' + timing :
      key === handoff ? '接续上一位导师，复查' + lens.label :
      match ? '追问涉及' + match : goal ? '目标涉及' + goal : key === 'engineering' && ctx.existing ? '可复用已有项目' : '补充' + lens.label
    return { role, key, reason, fit, score, previous }
  }).sort((a,b) => b.score - a.score || a.role.id.localeCompare(b.role.id))
  const limit = target || topology === 'selector' ? 1 : topology === 'parallel_fanout' ? 3 : 2
  const candidates = review.filter((item, i) => i === 0 || (item.fit > 0 && item.key !== 'wellbeing' && item.score >= 0))
  const chosen = candidates.filter((item,i) => candidates.findIndex(other => other.key === item.key) === i).slice(0,limit)
  if (topology === 'swarm' && chosen.length === 2 && chosen[0].previous && !ctx.distressed) chosen.reverse()
  const skipped = review.filter(r => !chosen.includes(r)).map(r => {
    const same = chosen.find(c => c.key === r.key)
    const cause = target ? '本次为点名提问' : same ? '该判断由' + same.role.name.split('·')[0].trim() + '负责'
      : r.fit === 0 ? '当前未涉及' + perspectives[r.key].label : '本轮先核验' + perspectives[chosen[0].key].label
    return r.role.name.split('·')[0].trim() + '（' + cause + '）'
  })
  return { chosen, skipped }
}
