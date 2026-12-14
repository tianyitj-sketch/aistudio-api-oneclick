<script setup lang="ts">
interface Props {
  variant?: 'green' | 'red' | 'amber' | 'blue' | 'gray'
  size?: 'sm' | 'md'
}

withDefaults(defineProps<Props>(), {
  variant: 'gray',
  size: 'md',
})
</script>

<template>
  <span
    class="inline-flex items-center justify-center font-semibold rounded-full transition-colors border"
    :class="[
      size === 'sm' ? 'px-2 py-0.5 text-[11px]' : 'px-2.5 py-0.5 text-xs',
      {
        'bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/25': variant === 'green',
        'bg-rose-500/12 text-rose-700 dark:text-rose-300 border-rose-500/25': variant === 'red',
        'bg-amber-500/12 text-amber-700 dark:text-amber-300 border-amber-500/25': variant === 'amber',
        'ed-badge-accent': variant === 'blue',
        'ed-badge-muted': variant === 'gray',
      },
    ]"
  >
    <slot />
  </span>
</template>
