<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { FileText, Stop, VolumeHigh } from 'reicon-vue'
import type { RoleSnapshot } from '../domain/interview'
import { avatarImage, portraitKey } from '../services/avatars'
import { reducedMotion } from '../services/motion'
import { getRoleTheme } from '../services/roleTheme'
import {
  finishCinematicFlyIn, stageState as stage,
  triggerStageBubbleClick, triggerStageBubbleEvidenceClick,
} from '../services/stageState'
import { isDarkTheme } from '../services/theme'
import { toggleSpeak, ttsState } from '../services/tts'
import { seatPose, shotSteps, wheelTrack, type SeatPose, type Shot, type View } from './seminar/seatWheel'
import AppIcon from './AppIcon.vue'

const emit = defineEmits<{ select: [role: RoleSnapshot] }>()
const route = useRoute()
const assets = import.meta.env.BASE_URL + 'stage/'
const views: View[] = ['front', 'left', 'right']
const frame = ref<HTMLElement>()
const room = ref<HTMLElement>()
const surface = ref<HTMLElement>()
const slots = new Map<string, HTMLElement>()
const failed = ref(new Set<string>())
const size = ref({ width: 0, height: 0 })
const interview = computed(() => route.name === 'interview')
const caption = computed(() => interview.value ? stage.speechBubble : null)
const reading = computed(() => ttsState.speakingKey === 'turn:' + caption.value?.turnId)

function slotRef(key: string, node: unknown) {
  if (node instanceof HTMLElement) slots.set(key, node)
  else slots.delete(key)
}

const roster = computed(() => stage.roles.map(role => {
  const model = portraitKey(role)
  const theme = getRoleTheme(role.id, role.name, role.expertise)
  return { role, model, key: role.id + ':' + model, name: role.name.split('·')[0].trim(), accent: theme.accent }
}))

const focusId = computed(() => {
  if (!interview.value) return undefined
  return [stage.inspectedRoleId, ttsState.speakingRoleId, stage.activeRoleId,
    caption.value?.roleId, stage.thinkingRoleId].find(id => id && roster.value.some(r => r.role.id === id))
})
const shot = computed<Shot>(() => ({
  ...size.value,
  keys: roster.value.map(r => r.key),
  focus: roster.value.findIndex(r => r.role.id === focusId.value),
}))

// Measure the actual controls, including wrapping, safe areas and the virtual keyboard.
// No measuring, projecting or rendering happens on idle frames.
let observer: ResizeObserver
let dock: HTMLElement | null = null
let hud: HTMLElement | null = null
function measure() {
  if (!surface.value || !frame.value || !stage.visible) return
  const bounds = surface.value.getBoundingClientRect()
  if (!bounds.width || !bounds.height) return
  const top = hud ? Math.max(0, hud.getBoundingClientRect().bottom - bounds.top + 6) : 0
  const bottom = dock ? Math.max(0, surface.value.clientHeight - dock.offsetTop + 6) : 0
  surface.value.style.setProperty('--frame-top', top + 'px')
  surface.value.style.setProperty('--frame-bottom', bottom + 'px')
  const { clientWidth: width, clientHeight: height } = frame.value
  if (width && height && (width !== size.value.width || height !== size.value.height)) {
    size.value = { width, height }
  }
}
function observeLayout() {
  if (!frame.value || !surface.value || !observer) return
  observer.disconnect()
  observer.observe(surface.value)
  observer.observe(frame.value)
  dock = interview.value ? document.querySelector('.iv-mobile-dock') : null
  hud = interview.value ? document.querySelector('.iv-stage-hud') : null
  if (hud) observer.observe(hud)
  if (dock) observer.observe(dock)
  measure()
}

function position(p: SeatPose) {
  return { transform: `translate3d(${p.x}px,${p.y}px,0)`, opacity: p.opacity }
}
function zoom(p: SeatPose) {
  return { transform: `scale(${p.height / 240})` }
}

function playTrack(node: HTMLElement, frames: Keyframe[], duration: number) {
  const last = frames[frames.length - 1]
  if (!node.animate) {
    Object.assign(node.style, last)
    return
  }
  const ongoing = node.getAnimations()
  // A new turn can arrive halfway through the previous one. Hand it the current pose.
  if (ongoing.length) {
    const current = getComputedStyle(node)
    frames[0] = { ...(last.transform && { transform: current.transform }),
      ...(last.opacity != null && { opacity: current.opacity }) }
    for (const animation of ongoing) animation.cancel()
    if (frames.length > 2) frames.splice(1, frames.length - 2)
  }
  Object.assign(node.style, last)
  if (duration && frames.length > 1 && !reducedMotion.matches && !document.hidden &&
    frames.some(f => f.transform !== last.transform || f.opacity !== last.opacity)) {
    node.animate(frames, { duration, easing: 'cubic-bezier(.39,0,.18,1)' })
  }
}

function frameSeats(next: Shot, prev: Shot) {
  if (!next.width || !next.height) return
  const steps = shotSteps(prev, next)
  const resized = next.width !== prev.width || next.height !== prev.height
  const duration = steps ? 400 + 90 * Math.abs(steps) : resized ? 0 : 380
  next.keys.forEach((key, index) => {
    const slot = slots.get(key)
    if (!slot) return
    const actor = slot.querySelector<HTMLElement>('.seat-body')!
    const oldIndex = prev.keys.indexOf(key)
    const target = seatPose(next, index)
    const path = steps ? wheelTrack({ ...prev, width: next.width, height: next.height }, next, index) :
      oldIndex === -1 ? [target] : [seatPose(prev, oldIndex), target]
    const changed = resized || oldIndex === -1 || steps || prev.focus !== next.focus ||
      prev.keys.length !== next.keys.length || oldIndex !== index
    if (!changed) return
    slot.inert = target.opacity === 0
    slot.style.zIndex = String(next.focus === index ? 10 : Math.round(target.y / next.height * 8))
    playTrack(slot, path.map(position), duration)
    playTrack(actor, path.map(zoom), duration)
    for (const view of actor.querySelectorAll<HTMLImageElement>('[data-view]')) {
      playTrack(view, path.map(p => ({ opacity: Number(p.view === view.dataset.view) })), duration)
    }
  })

  // Parallax and a short settling motion make the change of lens direction visible.
  if (steps && room.value?.animate && !reducedMotion.matches && !document.hidden) {
    room.value.getAnimations().forEach(a => a.cancel())
    room.value.animate([
      { transform: 'translateX(0)' },
      { transform: `translateX(${-Math.sign(steps) * 5}%)`, offset: .44 },
      { transform: 'translateX(0)' },
    ], { duration, easing: 'ease-in-out' })
  }
}
watch(shot, frameSeats, { flush: 'post' })

function presence(el: Element, done: () => void, leaving: boolean) {
  const person = el.querySelector<HTMLElement>('.seat-presence')
  if (!person?.animate || reducedMotion.matches || document.hidden) return done()
  if (leaving) (el as HTMLElement).inert = true
  person.getAnimations().forEach(a => a.cancel())
  const transition = person.animate(leaving ? [
    { transform: 'translateY(0) scale(1)', opacity: 1 },
    { transform: 'translateY(18px) scale(.72)', opacity: 0 },
  ] : [
    { transform: 'translateY(24px) scale(.72)', opacity: 0 },
    { transform: 'translateY(-4px) scale(1.035)', opacity: 1, offset: .7 },
    { transform: 'translateY(0) scale(1)', opacity: 1 },
  ], { duration: leaving ? 250 : 430, easing: 'cubic-bezier(.22,.66,.2,1)' })
  transition.finished.then(done, done)
}
function enter(el: Element, done: () => void) { presence(el, done, false) }
function leave(el: Element, done: () => void) { presence(el, done, true) }

watch([() => route.name, () => stage.sceneKey, () => stage.visible, () => stage.inspectedRoleId,
  () => stage.condensedProgress, () => Boolean(caption.value)], observeLayout, { flush: 'post' })
watch(() => stage.flyInToken, () => {
  if (!surface.value?.animate || reducedMotion.matches) return finishCinematicFlyIn()
  surface.value.animate([{ transform: 'scale(1.15)' }, { transform: 'scale(1)' }],
    { duration: 600, easing: 'ease-out' }).finished.then(finishCinematicFlyIn, finishCinematicFlyIn)
}, { flush: 'post' })
onMounted(() => {
  observer = new ResizeObserver(measure)
  observeLayout()
  stage.ready = true
  if (stage.flyInInProgress) finishCinematicFlyIn()
})
onUnmounted(() => {
  observer?.disconnect()
  slots.clear()
  finishCinematicFlyIn()
})
</script>

<template>
  <div
    ref="surface" class="mobile-scene"
    :class="{ 'is-interview': interview, 'is-night': isDarkTheme }"
    :data-speaker="focusId" :data-count="roster.length"
    role="region" aria-label="师生研讨圆桌舞台"
  >
    <img ref="room" class="room-art" :src="assets + (isDarkTheme ? 'campus-night.webp' : 'campus-day.webp')" alt="" />
    <div class="mobile-shot">
      <div v-if="caption && stage.condensedProgress < .62" class="turn-caption" :key="caption.turnId">
        <div class="caption-top">
          <strong>{{ caption.roleName.split('·')[0].trim() }}</strong>
          <span>第 {{ caption.round ?? caption.seq }} 轮</span>
          <button v-if="caption.evidenceCount" type="button" class="caption-evidence"
            @click="triggerStageBubbleEvidenceClick(caption, $event)">
            <AppIcon :icon="FileText" />{{ caption.evidenceCount }} 份依据
          </button>
          <button v-if="ttsState.supported" type="button" :aria-label="reading ? '停止朗读' : '朗读发言'"
            @click="toggleSpeak('turn:' + caption.turnId, caption.text, caption.roleId, caption.roleName)">
            <AppIcon :icon="reading ? Stop : VolumeHigh" />
          </button>
        </div>
        <button class="caption-text" type="button" aria-label="查看完整发言"
          @click="triggerStageBubbleClick(caption)">{{ caption.text }}</button>
      </div>

      <div ref="frame" class="turn-frame">
        <img class="desk-art" :src="assets + 'desk.webp'" alt="" />
        <TransitionGroup :css="false" @enter="enter" @leave="leave">
          <button v-for="person in roster" :key="person.key"
            :ref="el => slotRef(person.key, el)" type="button" class="seat-slot"
            :data-role="person.role.id" :aria-label="`查看${person.role.name}画像与发言`"
            :aria-current="focusId === person.role.id ? 'true' : undefined"
            :style="{ '--seat-color': person.accent }" @click="emit('select', person.role)">
            <span class="seat-presence">
              <span class="seat-body">
                <template v-if="!failed.has(person.model)">
                  <img v-for="view in views" :key="view" :data-view="view" decoding="async" draggable="false"
                    :src="assets + person.model + '-' + view + '.webp'" alt=""
                    @error="failed.add(person.model)" />
                </template>
                <img v-else class="seat-fallback" :src="avatarImage(person.role)" alt="" />
              </span>
              <span v-if="stage.condensedProgress < .62" class="seat-name">
                <i aria-hidden="true" /><span>{{ person.name }}</span>
              </span>
            </span>
          </button>
        </TransitionGroup>
      </div>
    </div>
  </div>
</template>

<style scoped>
.mobile-scene {
  position: relative;
  height: 100%;
  overflow: hidden;
  isolation: isolate;
  background: #c5ac8c;
  user-select: none;
  -webkit-user-select: none;
}
.mobile-scene.is-night { background: #182234; }
.room-art {
  position: absolute;
  inset: 0 -7%;
  width: 114%;
  height: 100%;
  max-width: none;
  object-fit: cover;
  pointer-events: none;
}
.mobile-shot {
  position: absolute;
  inset: var(--frame-top, 0px) 0 var(--frame-bottom, 0px);
  display: flex;
  flex-direction: column;
}
.turn-frame {
  position: relative;
  flex: 1;
  min-height: 0;
  container-type: size;
}
.desk-art {
  position: absolute;
  z-index: 1;
  width: 116%;
  max-width: none;
  left: -8%;
  height: 46%;
  top: 62%;
  pointer-events: none;
}
.is-interview .desk-art { height: 56%; top: 60%; }
.is-night .desk-art { filter: brightness(.70) saturate(.85); }
.is-night .seat-body img { filter: brightness(.88); }
.seat-slot {
  position: absolute;
  top: -48px;
  left: -24px;
  display: block;
  width: 48px;
  height: 48px;
  opacity: 0;
  border: 0;
  padding: 0;
  cursor: pointer;
  background: transparent;
  transform-origin: 50% 100%;
  -webkit-tap-highlight-color: transparent;
}
.seat-presence {
  display: block;
  position: relative;
  width: 100%;
  height: 100%;
  transform-origin: 50% 100%;
}
.seat-body {
  position: absolute;
  display: block;
  width: 304px;
  height: 240px;
  left: -128px;
  bottom: 0;
  transform-origin: 50% 100%;
}
.seat-body::before {
  content: '';
  position: absolute;
  inset: auto 10% -3px;
  height: 25px;
  background: radial-gradient(ellipse, #48210b82, transparent 69%);
}
.seat-body img {
  position: absolute;
  display: block;
  width: 100%;
  height: 100%;
  inset: 0;
  pointer-events: none;
}
.seat-body img[data-view] { opacity: 0; }
.seat-body .seat-fallback {
  width: 70%;
  height: auto;
  inset: auto 15% 6%;
  border-radius: 50%;
}
.seat-name {
  position: absolute;
  left: 50%;
  top: 96%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  line-height: 1.3;
  font-weight: 600;
  white-space: nowrap;
  max-width: min(23cqw, 92px);
  overflow: hidden;
  padding: 5px 9px;
  color: white;
  background: linear-gradient(#414758, #202533);
  border: 1px solid #ffffff5c;
  border-radius: 8px;
  box-shadow: 0 3px 5px #4728134d;
  text-shadow: none;
}
.seat-name i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: color-mix(in srgb, var(--seat-color) 65%, white);
  flex-shrink: 0;
}
.seat-name span {
  overflow: hidden;
  text-overflow: ellipsis;
}
.seat-slot[aria-current] .seat-name {
  background: color-mix(in srgb, var(--seat-color) 68%, #111426);
  border-color: white;
}
.seat-slot:focus-visible { outline: none; }
.seat-slot:focus-visible .seat-name { outline: 3px solid white; }
.mobile-scene:not(.is-interview):is([data-count='5'], [data-count='6']) .seat-name {
  font-size: 11px;
  gap: 3px;
  padding-inline: 5px;
  max-width: 15.5cqw;
}
.mobile-scene:not(.is-interview)[data-count='6'] .seat-name i { display: none; }
@container (max-width: 350px) {
  .seat-name { padding-inline: 6px; }
  .mobile-scene[data-count='6'] .seat-name { padding-inline: 3px; }
}
.turn-caption {
  position: relative;
  margin: 0 12px;
  padding: 7px 13px 10px;
  border: 1px solid var(--glass-border);
  border-radius: 18px;
  background: var(--modal-bg);
  color: var(--text);
  box-shadow: 0 5px 18px #18203926;
}
.caption-top {
  display: flex;
  gap: 8px;
  align-items: center;
  color: var(--text-secondary);
  font-size: 12px;
}
.caption-top strong { color: var(--text); font-size: 14px; }
.caption-top span { margin-right: auto; }
.turn-caption button {
  color: inherit;
  background: none;
  border: none;
  padding: 0;
  font-size: inherit;
}
.caption-top button {
  min-width: 30px;
  min-height: 30px;
  display: inline-flex;
  gap: 4px;
  align-items: center;
  justify-content: center;
}
.caption-top .caption-evidence { color: var(--accent); }
.turn-caption .caption-text {
  display: -webkit-box;
  width: 100%;
  overflow: hidden;
  font-size: 14px;
  line-height: 1.5;
  height: 3em;
  text-align: left;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}
@media (max-height: 740px) {
  .turn-caption .caption-text { height: 1.5em; -webkit-line-clamp: 1; }
}
@media (max-width: 959px) and (orientation: landscape) and (max-height: 560px) {
  :global(.mobile-app-shell[data-route='interview'] .persistent-roundtable) {
    max-width: none;
    width: 100%;
  }
  :global(.mobile-app-shell[data-route='interview'] .stage-top-slot) {
    position: fixed;
    top: calc(58px + var(--safe-top));
    width: 48%;
    left: 0;
  }
  :global(.mobile-app-shell[data-route='interview'] .iv-stage-hud) {
    flex-wrap: nowrap;
    margin-right: 0 !important;
  }
  .is-interview .mobile-shot { bottom: calc(74px + var(--safe-bottom)); width: 48%; }
  .turn-caption { margin-right: 0; }
  :global(.mobile-app-shell[data-route='interview'] .iv-mobile-dock.meeting-bottom-dock) {
    width: 48%;
    left: auto;
    right: 10px;
    transform: none;
    max-height: calc(100dvh - 155px - var(--safe-bottom) - var(--safe-top));
    overflow-y: auto;
  }
}
</style>
