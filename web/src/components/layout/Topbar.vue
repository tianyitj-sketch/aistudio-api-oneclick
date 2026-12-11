<script setup lang="ts">
import { Menu, Key, RefreshCw, ShieldAlert, ShieldCheck, Sun, Moon, Clock } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth.ts'
import { useThemeStore, type ThemePreference } from '@/stores/theme.ts'

defineProps<{
  title: string
  refreshing?: boolean
}>()

const emit = defineEmits<{
  toggleSidebar: []
  openTokenModal: []
  refresh: []
}>()

const authStore = useAuthStore()
const themeStore = useThemeStore()

const THEME_MODES: { id: ThemePreference; label: string; tip: string }[] = [
  { id: 'auto', label: '自动', tip: '按时间自动切换：07:00~19:00 白天冰川 / 19:00~07:00 夜晚深空' },
  { id: 'light', label: '白天', tip: '固定白天模式（冰川渐变）' },
  { id: 'dark', label: '夜晚', tip: '固定夜晚模式（深空赛博指挥舱）' },
]
</script>

<template>
  <header
    class="h-16 backdrop-blur-2xl border-b px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30 transition-colors"
    :class="themeStore.isDark
      ? 'bg-[#070b16]/82 border-cyan-400/18'
      : 'bg-white/75 border-white/95 shadow-[0_4px_20px_-14px_rgba(15,23,42,0.12)]'"
  >
    <div class="flex items-center gap-3 min-w-0">
      <button
        type="button"
        class="lg:hidden p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"
        @click="emit('toggleSidebar')"
      >
        <Menu class="w-5 h-5" />
      </button>
      <h1 class="text-base sm:text-lg font-black tracking-tight truncate grad-title">
        {{ title }}
      </h1>
    </div>

    <div class="flex items-center gap-2 sm:gap-2.5">
      <!-- Auth State Badge -->
      <div
        v-if="!authStore.authEnabled"
        class="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-50 border border-amber-200/70 text-[11px] font-medium text-amber-800"
        title="服务端未设置 AISTUDIO_WEB_PASSWORD，当前处于免密公开访问模式"
      >
        <ShieldAlert class="w-3.5 h-3.5 text-amber-600 shrink-0" />
        <span>免密模式</span>
      </div>
      <div
        v-else
        class="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-50 border border-emerald-200/70 text-[11px] font-medium text-emerald-800"
        title="服务端已启用 AISTUDIO_WEB_PASSWORD 控制台鉴权"
      >
        <ShieldCheck class="w-3.5 h-3.5 text-emerald-600 shrink-0" />
        <span>鉴权已启用</span>
      </div>

      <!-- 昼夜三态切换：按时间自动 / 手动白天 B / 手动夜晚 A -->
      <div
        class="inline-flex items-center p-0.5 rounded-xl border text-[11px] font-semibold"
        :class="themeStore.isDark
          ? 'bg-slate-900/90 border-cyan-400/25'
          : 'bg-slate-100/90 border-slate-200/80'"
      >
        <button
          v-for="m in THEME_MODES"
          :key="m.id"
          type="button"
          class="inline-flex items-center gap-1 px-2 sm:px-2.5 py-1 rounded-lg transition-all cursor-pointer"
          :class="themeStore.preference === m.id
            ? (themeStore.isDark
              ? 'bg-cyan-500/25 text-cyan-200 shadow-xs'
              : 'bg-white text-indigo-700 shadow-xs')
            : (themeStore.isDark
              ? 'text-slate-400 hover:text-slate-200'
              : 'text-slate-500 hover:text-slate-800')"
          :title="m.tip"
          @click="themeStore.setTheme(m.id)"
        >
          <Clock v-if="m.id === 'auto'" class="w-3 h-3 shrink-0" />
          <Sun v-else-if="m.id === 'light'" class="w-3 h-3 text-amber-500 shrink-0" />
          <Moon v-else class="w-3 h-3 text-cyan-400 shrink-0" />
          <span class="hidden sm:inline">{{ m.label }}</span>
        </button>
      </div>

      <button
        type="button"
        :disabled="refreshing"
        class="p-2 text-slate-500 hover:text-brand-600 dark:text-slate-400 dark:hover:text-cyan-300 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-xl transition-all cursor-pointer disabled:opacity-50"
        title="刷新数据"
        @click="emit('refresh')"
      >
        <RefreshCw
          class="w-4 h-4 transition-transform"
          :class="{ 'animate-spin text-brand-600': refreshing }"
        />
      </button>

      <button
        v-if="authStore.authEnabled"
        type="button"
        class="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200 bg-slate-100/90 dark:bg-slate-800/90 hover:bg-slate-200/80 dark:hover:bg-slate-700 rounded-xl transition-colors cursor-pointer"
        @click="emit('openTokenModal')"
      >
        <Key class="w-3.5 h-3.5 text-slate-500 dark:text-cyan-400" />
        <span class="hidden sm:inline">密码设置</span>
        <span class="sm:hidden">密码</span>
      </button>
    </div>
  </header>
</template>
