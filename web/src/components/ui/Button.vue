<script setup lang="ts">
import { Loader2 } from 'lucide-vue-next'

interface Props {
  variant?: 'primary' | 'secondary' | 'danger' | 'ghost' | 'outline'
  size?: 'sm' | 'md' | 'lg'
  loading?: boolean
  disabled?: boolean
  type?: 'button' | 'submit' | 'reset'
}

withDefaults(defineProps<Props>(), {
  variant: 'secondary',
  size: 'md',
  loading: false,
  disabled: false,
  type: 'button',
})
</script>

<template>
  <button
    :type="type"
    :disabled="disabled || loading"
    class="inline-flex items-center justify-center font-medium rounded-xl transition-all select-none disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer active:scale-[0.98]"
    :class="[
      size === 'sm' ? 'px-3 py-1.5 text-xs gap-1.5' : size === 'lg' ? 'px-5 py-2.5 text-base gap-2.5' : 'px-4 py-2 text-sm gap-2',
      {
        'bg-gradient-to-r from-sky-500 to-indigo-600 hover:from-sky-600 hover:to-indigo-700 dark:from-cyan-500 dark:to-indigo-600 dark:hover:from-cyan-400 dark:hover:to-indigo-500 text-white font-semibold shadow-sm shadow-indigo-500/25 dark:shadow-cyan-500/20 focus:ring-2 focus:ring-brand-400/40': variant === 'primary',
        'bg-white hover:bg-slate-50 dark:bg-slate-900/90 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-100 border border-slate-200/90 dark:border-cyan-400/25 shadow-2xs focus:ring-2 focus:ring-slate-200': variant === 'secondary',
        'bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 focus:ring-2 focus:ring-rose-200': variant === 'danger',
        'hover:bg-slate-100 text-slate-600 dark:text-slate-300 focus:ring-2 focus:ring-slate-200': variant === 'ghost',
        'border border-slate-300/90 dark:border-cyan-400/25 bg-white/80 dark:bg-slate-900/80 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 hover:border-brand-300/80': variant === 'outline',
      },
    ]"
  >
    <Loader2
      v-if="loading"
      class="w-4 h-4 animate-spin shrink-0"
    />
    <slot />
  </button>
</template>
