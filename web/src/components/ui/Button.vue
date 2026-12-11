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
        'bg-gradient-to-r from-brand-500 to-brand-600 hover:from-brand-600 hover:to-brand-700 text-white shadow-sm shadow-brand-500/25 hover:shadow-brand-500/35 focus:ring-2 focus:ring-brand-400/40': variant === 'primary',
        'bg-white hover:bg-slate-50 text-slate-700 border border-slate-200/90 shadow-2xs focus:ring-2 focus:ring-slate-200': variant === 'secondary',
        'bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 focus:ring-2 focus:ring-rose-200': variant === 'danger',
        'hover:bg-slate-100 text-slate-600 focus:ring-2 focus:ring-slate-200': variant === 'ghost',
        'border border-slate-300/90 text-slate-700 hover:bg-slate-50 hover:border-brand-300/80': variant === 'outline',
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
