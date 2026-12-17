<script setup lang="ts">
import { computed, defineAsyncComponent, onUnmounted, ref } from 'vue'
import { Capacitor } from '@capacitor/core'
import type { RoleSnapshot } from '../domain/interview'
import {
  stageState,
  triggerStageAddRole,
  triggerStageBubbleClick,
  triggerStageBubbleEvidenceClick,
  triggerStageSaveRole,
  triggerStageSelectRole,
} from '../services/stageState'
import ParticipantEditDialog from './ParticipantEditDialog.vue'
import MobileRoundtable from './MobileRoundtable.vue'

const RoundtableScene = defineAsyncComponent(() => import('./RoundtableScene.vue'))
// The native app, phone preview and mobile browsers never need the Three.js chunk.
const phone = window.matchMedia('(max-width: 959px), (pointer: coarse)')
const mobile = ref(Capacitor.isNativePlatform() || phone.matches)
function updateViewport() {
  mobile.value = Capacitor.isNativePlatform() || phone.matches
}
phone.addEventListener('change', updateViewport)
onUnmounted(() => phone.removeEventListener('change', updateViewport))

const dragActive = ref(false)
const participantDialog = ref<InstanceType<typeof ParticipantEditDialog>>()

const stageMotionStyle = computed(() => {
  const p = stageState.condensedProgress
  const eased = p * p * (3 - 2 * p)
  return {
    '--scene-lift': `${-44 * eased}px`,
    '--scene-scale': `${1 - eased * 0.12}`,
    '--scene-opacity': `${1 - eased * 0.85}`,
    '--scene-label-opacity': `${Math.max(0, 1 - p * 1.6)}`,
  }
})

function onDragOver(event: DragEvent) {
  if (!stageState.editable) return
  event.preventDefault()
  dragActive.value = true
  if (event.dataTransfer) event.dataTransfer.dropEffect = 'copy'
}

function onDragLeave() {
  dragActive.value = false
}

function onDrop(event: DragEvent) {
  dragActive.value = false
  if (!stageState.editable) return
  event.preventDefault()
  const roleId = event.dataTransfer?.getData('application/x-roundtable-role')
  const role = stageState.catalogRoles.find((item) => item.id === roleId)
  if (role) triggerStageAddRole(role)
}

function handleSelectRole(role: RoleSnapshot) {
  if (triggerStageSelectRole(role)) return
  participantDialog.value?.open(role)
}
</script>

<template>
  <section
    v-show="stageState.visible"
    class="persistent-roundtable"
    :class="{
      'is-condensed': stageState.condensedProgress > 0.85,
      'is-student-focus': stageState.cameraMode === 'student-third-person',
    }"
    :style="stageMotionStyle"
    aria-label="圆桌主舞台"
  >
    <div
      class="roundtable-panel"
      :class="{ 'is-role-dragover': dragActive }"
      data-roundtable-dropzone
      @dragover="onDragOver"
      @dragleave="onDragLeave"
      @drop="onDrop"
    >
      <MobileRoundtable v-if="mobile" @select="handleSelectRole" />
      <RoundtableScene
        v-else
        :roles="stageState.roles"
        :scene-key="stageState.sceneKey"
        :camera-mode="stageState.cameraMode"
        :active-role-id="stageState.inspectedRoleId ?? stageState.activeRoleId"
        :thinking-role-id="stageState.thinkingRoleId"
        :link-from-role-id="stageState.linkFromRoleId"
        :link-to-role-id="stageState.linkToRoleId"
        :role-actions="stageState.roleActions"
        :role-emotions="stageState.roleEmotions"
        :fly-in-token="stageState.flyInToken"
        :speech-bubble="stageState.speechBubble"
        :labels-visible="stageState.condensedProgress < 0.62"
        @select="handleSelectRole"
        @bubble-click="triggerStageBubbleClick"
        @bubble-evidence-click="triggerStageBubbleEvidenceClick"
      />
    </div>

    <ParticipantEditDialog ref="participantDialog" @save="triggerStageSaveRole" />
  </section>
</template>
