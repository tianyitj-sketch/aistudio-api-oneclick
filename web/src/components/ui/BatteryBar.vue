<script setup lang="ts">
import { computed } from 'vue'

interface Props {
  percent: number
  muted?: boolean
  forceLow?: boolean
  size?: 'sm' | 'md'
}

const props = withDefaults(defineProps<Props>(), {
  muted: false,
  forceLow: false,
  size: 'md',
})

const clamped = computed(() => {
  const n = Number(props.percent)
  if (!Number.isFinite(n) || n <= 0) return 0
  return Math.min(100, Math.max(0, n))
})

const fillClass = computed(() => {
  if (props.muted) return 'battery-fill-muted'
  if (props.forceLow || clamped.value <= 20) return 'battery-fill-low'
  if (clamped.value <= 50) return 'battery-fill-mid'
  return 'battery-fill-high'
})
</script>

<template>
  <div class="battery-shell">
    <div
      class="battery-body"
      :class="size === 'sm' ? 'battery-body-sm' : ''"
    >
      <div
        class="battery-fill"
        :class="fillClass"
        :style="{ width: `${clamped}%` }"
      />
      <div class="battery-ticks" />
    </div>
    <div
      class="battery-cap"
      :class="size === 'sm' ? 'battery-cap-sm' : ''"
    />
  </div>
</template>
