<script setup lang="ts">
import { useToastStore } from '@/stores/toast.ts'
import { CheckCircle2, AlertCircle, AlertTriangle, Info, X } from 'lucide-vue-next'

const toastStore = useToastStore()
</script>

<template>
  <!-- 固定在右下角，既不遮挡顶部导航栏，也不遮挡页面右上角操作按钮 -->
  <div class="fixed bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm w-full pointer-events-none px-4 sm:px-0">
    <TransitionGroup
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="opacity-0 translate-y-[8px] scale-95"
      enter-to-class="opacity-100 translate-y-0 scale-100"
      leave-active-class="transition duration-150 ease-in"
      leave-from-class="opacity-100 translate-y-0 scale-100"
      leave-to-class="opacity-0 translate-y-[8px] scale-95"
    >
      <div
        v-for="toast in toastStore.toasts"
        :key="toast.id"
        class="toast-card pointer-events-auto flex items-start gap-3 p-3.5 rounded-2xl border text-xs sm:text-sm font-medium transition-all"
        :class="{
          'border-emerald-300 dark:border-emerald-400/50 text-emerald-900 dark:text-emerald-200': toast.type === 'success',
          'border-rose-300 dark:border-rose-400/50 text-rose-900 dark:text-rose-200': toast.type === 'error',
          'border-amber-300 dark:border-amber-400/50 text-amber-900 dark:text-amber-200': toast.type === 'warning',
          'border-sky-300 dark:border-cyan-400/50 text-sky-900 dark:text-cyan-200': toast.type === 'info',
        }"
      >
        <CheckCircle2
          v-if="toast.type === 'success'"
          class="w-4 h-4 text-emerald-500 dark:text-emerald-400 shrink-0 mt-0.5"
        />
        <AlertCircle
          v-else-if="toast.type === 'error'"
          class="w-4 h-4 text-rose-500 dark:text-rose-400 shrink-0 mt-0.5"
        />
        <AlertTriangle
          v-else-if="toast.type === 'warning'"
          class="w-4 h-4 text-amber-500 dark:text-amber-400 shrink-0 mt-0.5"
        />
        <Info
          v-else
          class="w-4 h-4 text-sky-500 dark:text-cyan-400 shrink-0 mt-0.5"
        />

        <div class="flex-1 leading-snug break-words">
          {{ toast.message }}
        </div>

        <button
          type="button"
          class="text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 rounded-lg p-0.5 transition-colors cursor-pointer"
          @click="toastStore.remove(toast.id)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>
