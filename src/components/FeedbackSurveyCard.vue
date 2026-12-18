<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import {
  CheckCircle,
  Download,
  Edit,
  Search,
  Sparkles,
  Star,
  ThumbsUp,
} from 'reicon-vue'
import type { RoleSnapshot, Turn } from '../domain/interview'
import {
  exportFeedbackReport,
  FEEDBACK_DIMENSIONS,
  FEEDBACK_PRESET_TAGS,
  feedbackState,
  getFeedbackSummaryStats,
  getSessionFeedback,
  saveSessionFeedback,
  type FeedbackRatings,
  type SessionFeedback,
} from '../services/feedback'
import { getRoleTheme } from '../services/roleTheme'
import AppIcon from './AppIcon.vue'
import '../styles/result-rag.css'

const props = withDefaults(defineProps<{
  sessionKey: string
  mode: 'live' | 'replay' | 'local'
  projectTitle: string
  turns?: Turn[]
  roles?: RoleSnapshot[]
}>(), {
  turns: () => [],
  roles: () => [],
})

const emit = defineEmits<{
  submitted: [feedback: SessionFeedback]
}>()

const RATING_LABELS: Record<number, string> = {
  0: '请选择',
  1: '待大幅提升',
  2: '略有偏差',
  3: '基本符合',
  4: '比较契合',
  5: '非常精准',
}

const ratings = reactive<FeedbackRatings>({
  personaAccuracy: 0,
  matchQuality: 0,
  contentDepth: 0,
  roleDistinctness: 0,
  evidenceTrust: 0,
})

const hoverRatings = reactive<Partial<Record<keyof FeedbackRatings, number>>>({})
const selectedTags = ref<string[]>([])
const comment = ref('')
const isEditing = ref(true)
const exportNotice = ref('')

const savedRecord = computed<SessionFeedback | undefined>(() =>
  feedbackState.bySession[props.sessionKey],
)

const hasSubmitted = computed(() => Boolean(savedRecord.value?.submittedAt))
const showReceipt = computed(() => hasSubmitted.value && !isEditing.value)

const summaryStats = computed(() => {
  // Touch feedbackState.bySession reactively so stats always refresh immediately
  void Object.keys(feedbackState.bySession).length
  return getFeedbackSummaryStats()
})

const roleMap = computed(() => new Map(props.roles.map((r) => [r.id, r])))
const turnMap = computed(() => new Map(props.turns.map((t) => [t.id, t])))

interface ReactionItem {
  turnId: string
  speaker: string
  round: number
  accent: string
  topic: string
}

function mapReactionTurns(ids: string[]): ReactionItem[] {
  return ids.map((turnId) => {
    const turn = turnMap.value.get(turnId)
    const role = turn ? roleMap.value.get(turn.roleId) : undefined
    const shortName = (role?.name || '导师').split('·')[0]?.trim() || '导师'
    const theme = getRoleTheme(role?.id || '', role?.name, role?.expertise)
    return {
      turnId,
      speaker: shortName,
      round: turn ? (turn.round ?? turn.seq) : 0,
      accent: theme.accent,
      topic: turn?.topic || '关键发言',
    }
  })
}

const helpfulHighlights = computed(() =>
  mapReactionTurns(savedRecord.value?.helpfulTurnIds ?? []),
)

const digDeeperHighlights = computed(() =>
  mapReactionTurns(savedRecord.value?.digDeeperTurnIds ?? []),
)

const answered = computed(() => FEEDBACK_DIMENSIONS.filter(dim => ratings[dim.key] > 0).length)
const complete = computed(() => answered.value === FEEDBACK_DIMENSIONS.length)
const currentAverage = computed(() => {
  if (!complete.value) return '未评分'
  const source = showReceipt.value && savedRecord.value ? savedRecord.value.ratings : ratings
  const sum = FEEDBACK_DIMENSIONS.reduce((acc, dim) => acc + source[dim.key], 0)
  return (sum / FEEDBACK_DIMENSIONS.length).toFixed(1)
})

function hydrateFromSaved() {
  const existing = getSessionFeedback(props.sessionKey)
  exportNotice.value = ''
  if (existing && existing.submittedAt) {
    ratings.personaAccuracy = existing.ratings.personaAccuracy
    ratings.matchQuality = existing.ratings.matchQuality
    ratings.contentDepth = existing.ratings.contentDepth
    ratings.roleDistinctness = existing.ratings.roleDistinctness
    ratings.evidenceTrust = existing.ratings.evidenceTrust
    selectedTags.value = [...existing.tags]
    comment.value = existing.comment
    isEditing.value = false
  } else {
    ratings.personaAccuracy = 0
    ratings.matchQuality = 0
    ratings.contentDepth = 0
    ratings.roleDistinctness = 0
    ratings.evidenceTrust = 0
    selectedTags.value = []
    comment.value = ''
    isEditing.value = true
  }
}

watch(() => props.sessionKey, hydrateFromSaved, { immediate: true })
watch(() => savedRecord.value?.submittedAt, (stamp, previous) => {
  if (stamp && stamp !== previous && !isEditing.value) hydrateFromSaved()
  if (stamp && !previous && !answered.value) hydrateFromSaved()
})

function setDimensionRating(key: keyof FeedbackRatings, value: number) {
  ratings[key] = value
}

function displayedScore(key: keyof FeedbackRatings): number {
  return hoverRatings[key] ?? ratings[key]
}

function toggleTag(tag: string) {
  if (selectedTags.value.includes(tag)) {
    selectedTags.value = selectedTags.value.filter((t) => t !== tag)
  } else {
    selectedTags.value = [...selectedTags.value, tag]
  }
}

function handleSubmit() {
  if (!complete.value) return
  const saved = saveSessionFeedback({
    sessionKey: props.sessionKey,
    mode: props.mode,
    projectTitle: props.projectTitle,
    ratings: { ...ratings },
    tags: [...selectedTags.value],
    comment: comment.value,
  })
  isEditing.value = false
  exportNotice.value = ''
  emit('submitted', saved)
}

function startEdit() {
  const existing = savedRecord.value
  if (existing) {
    ratings.personaAccuracy = existing.ratings.personaAccuracy
    ratings.matchQuality = existing.ratings.matchQuality
    ratings.contentDepth = existing.ratings.contentDepth
    ratings.roleDistinctness = existing.ratings.roleDistinctness
    ratings.evidenceTrust = existing.ratings.evidenceTrust
    selectedTags.value = [...existing.tags]
    comment.value = existing.comment
  }
  isEditing.value = true
}

function handleExportSummary() {
  exportFeedbackReport()
  exportNotice.value = '已导出本机用户评测汇总 JSON。'
}

function formatSubmittedTime(iso?: string): string {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  return `${d.getMonth() + 1}月${d.getDate()}日 ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}
</script>

<template>
  <section class="feedback-card surface-card" aria-labelledby="feedback-survey-heading">
    <header class="feedback-head">
      <div class="feedback-head-copy">
        <span class="report-kicker">
          <AppIcon :icon="Sparkles" />
          <span>体验评测与画像准确度反馈</span>
        </span>
        <h2 id="feedback-survey-heading" class="report-section-title">
          {{ showReceipt ? '评测回执与本机评分统计' : '这场圆桌是否真正帮到了你？' }}
        </h2>
        <p class="report-section-sub">
          {{
            showReceipt
              ? '你的评分已计入本机评测看板，可随 Markdown 报告一同留档或导出汇总数据。'
              : '请独立评价画像、推荐、可执行度、角色差异和依据。仅保存在此设备，可导出。'
          }}
        </p>
      </div>

      <div class="feedback-score-pill" aria-label="当前综合评分">
        <strong>{{ currentAverage }}</strong>
        <span v-if="complete">/ 5.0</span>
        <span v-else>{{ answered }}/5 项</span>
      </div>
    </header>

    <!-- Micro-feedback captured during the roundtable conversation -->
    <div v-if="helpfulHighlights.length || digDeeperHighlights.length" class="feedback-micro-strip">
      <span class="feedback-micro-title">对话中标记的关键观点</span>
      <div class="feedback-micro-chips">
        <span
          v-for="item in helpfulHighlights"
          :key="`help-${item.turnId}`"
          class="feedback-micro-chip is-helpful"
          :style="{ '--chip-accent': item.accent }"
        >
          <AppIcon :icon="ThumbsUp" />
          <span>有启发 · {{ item.speaker }}<template v-if="item.round"> 第{{ item.round }}轮</template></span>
        </span>
        <span
          v-for="item in digDeeperHighlights"
          :key="`deep-${item.turnId}`"
          class="feedback-micro-chip is-deeper"
          :style="{ '--chip-accent': item.accent }"
        >
          <AppIcon :icon="Search" />
          <span>想深挖 · {{ item.speaker }}<template v-if="item.round"> 第{{ item.round }}轮</template></span>
        </span>
      </div>
    </div>

    <!-- SUBMITTED RECEIPT + SITE-WIDE STATS -->
    <div v-if="showReceipt && savedRecord" class="feedback-receipt-grid">
      <div class="feedback-receipt-panel">
        <div class="feedback-receipt-top">
          <span class="feedback-submitted-badge">
            <AppIcon :icon="CheckCircle" />
            <span>已提交反馈 · {{ formatSubmittedTime(savedRecord.submittedAt) }}</span>
          </span>
        </div>

        <ul class="feedback-meter-list">
          <li v-for="dim in FEEDBACK_DIMENSIONS" :key="dim.key" class="feedback-meter-row">
            <div class="feedback-meter-head">
              <span class="feedback-meter-label">{{ dim.label }}</span>
              <span class="feedback-meter-val">
                <strong>{{ savedRecord.ratings[dim.key] }}.0</strong>
                <small v-if="summaryStats.totalSubmissions > 1">
                  本机均 {{ summaryStats.averages[dim.key].toFixed(1) }}
                </small>
              </span>
            </div>
            <div class="feedback-meter-track" role="progressbar" :aria-valuenow="savedRecord.ratings[dim.key]" aria-valuemin="1" aria-valuemax="5">
              <div
                class="feedback-meter-fill"
                :style="{ width: `${(savedRecord.ratings[dim.key] / 5) * 100}%` }"
              />
            </div>
          </li>
        </ul>

        <div v-if="savedRecord.tags.length" class="feedback-receipt-tags">
          <span v-for="tag in savedRecord.tags" :key="tag" class="feedback-tag-chip is-selected is-readonly">
            {{ tag }}
          </span>
        </div>

        <p v-if="savedRecord.comment" class="feedback-receipt-comment">
          “{{ savedRecord.comment }}”
        </p>
      </div>

      <aside class="feedback-stats-panel" aria-label="本机累计评测统计">
        <div class="feedback-stats-kpis">
          <div class="feedback-kpi">
            <strong>{{ summaryStats.totalSubmissions }}</strong>
            <span>累计评测场次</span>
          </div>
          <div class="feedback-kpi">
            <strong>{{ summaryStats.overallAverage.toFixed(1) }}</strong>
            <span>本机综合均分</span>
          </div>
          <div class="feedback-kpi">
            <strong>{{ summaryStats.totalHelpfulTurns + summaryStats.totalDigDeeperTurns }}</strong>
            <span>累计观点标注</span>
          </div>
        </div>

        <div v-if="summaryStats.topTags.length" class="feedback-top-tags">
          <span class="feedback-stats-sub">高频体验亮点</span>
          <div class="feedback-top-tag-list">
            <span v-for="item in summaryStats.topTags" :key="item.tag" class="feedback-stat-pill">
              {{ item.tag }}
              <em>×{{ item.count }}</em>
            </span>
          </div>
        </div>

        <div class="feedback-receipt-actions">
          <button type="button" class="report-btn is-secondary" @click="startEdit">
            <AppIcon :icon="Edit" />
            <span>修改评价</span>
          </button>
          <button type="button" class="report-btn is-accent-soft" @click="handleExportSummary">
            <AppIcon :icon="Download" />
            <span>导出评测汇总 JSON</span>
          </button>
        </div>

        <p v-if="exportNotice" class="feedback-notice" role="status">{{ exportNotice }}</p>
      </aside>
    </div>

    <!-- INTERACTIVE 5-DIMENSION SURVEY FORM -->
    <form v-else class="feedback-form" @submit.prevent="handleSubmit">
      <div class="feedback-dimensions-grid">
        <div v-for="dim in FEEDBACK_DIMENSIONS" :key="dim.key" class="feedback-dim-item">
          <div class="feedback-dim-copy">
            <strong class="feedback-dim-label">{{ dim.label }}</strong>
            <span class="feedback-dim-hint">{{ dim.hint }}</span>
          </div>

          <div
            class="feedback-star-row"
            role="radiogroup"
            :aria-label="dim.label"
            @mouseleave="hoverRatings[dim.key] = undefined"
          >
            <div class="feedback-stars">
              <button
                v-for="score in [1, 2, 3, 4, 5]"
                :key="score"
                type="button"
                role="radio"
                class="feedback-star-btn"
                :class="{ 'is-filled': score <= displayedScore(dim.key) }"
                :aria-checked="ratings[dim.key] === score"
                :aria-label="`${dim.label} ${score} 分：${RATING_LABELS[score]}`"
                @mouseenter="hoverRatings[dim.key] = score"
                @focus="hoverRatings[dim.key] = score"
                @blur="hoverRatings[dim.key] = undefined"
                @click="setDimensionRating(dim.key, score)"
              >
                <AppIcon :icon="Star" />
              </button>
            </div>
            <span class="feedback-score-desc">
              <strong v-if="ratings[dim.key]">{{ ratings[dim.key] }}分</strong>
              <span>{{ RATING_LABELS[displayedScore(dim.key)] }}</span>
            </span>
          </div>
        </div>
      </div>

      <div class="feedback-tags-block">
        <span class="feedback-block-label">快捷体验标签（可多选）</span>
        <div class="feedback-tag-cloud">
          <button
            v-for="tag in FEEDBACK_PRESET_TAGS"
            :key="tag"
            type="button"
            class="feedback-tag-chip"
            :class="{ 'is-selected': selectedTags.includes(tag) }"
            :aria-pressed="selectedTags.includes(tag)"
            @click="toggleTag(tag)"
          >
            {{ tag }}
          </button>
        </div>
      </div>

      <label class="feedback-comment-block">
        <span class="feedback-block-label">
          <span>补充建议或未解决的困惑（选填）</span>
          <small>{{ comment.length }} / 1000</small>
        </span>
        <textarea
          v-model="comment"
          class="feedback-textarea"
          rows="3"
          maxlength="1000"
          placeholder="例如：希望周教授把 4 周基线复现拆到每日任务，或补充更多双非保研样本…"
        />
      </label>

      <div class="feedback-form-foot">
        <button v-if="hasSubmitted" type="button" class="report-btn is-secondary" @click="isEditing = false">
          取消修改
        </button>
        <span v-if="!complete" class="meta-text" role="status">还有 {{ 5 - answered }} 项未评</span>
        <button type="submit" :disabled="!complete" class="report-btn is-primary">
          <AppIcon :icon="CheckCircle" />
          <span>{{ hasSubmitted ? '更新体验反馈' : '提交体验反馈' }}</span>
        </button>
      </div>
    </form>
  </section>
</template>
