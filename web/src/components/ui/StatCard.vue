<script setup lang="ts">
interface Props {
  label: string
  value: string | number
  subValue?: string
  color?: 'default' | 'green' | 'amber' | 'red' | 'blue'
}

withDefaults(defineProps<Props>(), {
  subValue: '',
  color: 'default',
})
</script>

<template>
  <div
    class="rounded-2xl p-5 border transition-colors"
    :style="{
      backgroundColor: 'var(--ed-card-glass)',
      borderColor: 'var(--ed-border)',
    }"
  >
    <div
      class="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider mb-2"
      style="color: var(--ed-muted)"
    >
      <span>{{ label }}</span>
      <slot name="icon" />
    </div>
    <div class="flex items-baseline gap-2">
      <div
        class="ed-serif text-3xl font-bold tracking-tight truncate max-w-full tabular-nums"
        :class="{
          'text-emerald-600 dark:text-emerald-400': color === 'green',
          'text-amber-600 dark:text-amber-400': color === 'amber',
          'text-rose-600 dark:text-rose-400': color === 'red',
        }"
        :style="color === 'blue' ? { color: 'var(--ed-accent)' } : color === 'default' ? { color: 'var(--ed-ink)' } : {}"
      >
        {{ value }}
      </div>
      <span
        v-if="subValue"
        class="text-xs font-medium"
        style="color: var(--ed-subtle)"
      >{{ subValue }}</span>
    </div>
  </div>
</template>
