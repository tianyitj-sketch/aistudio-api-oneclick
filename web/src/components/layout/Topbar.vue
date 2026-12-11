<script setup lang="ts">
import { Menu, Key, RefreshCw, ShieldAlert, ShieldCheck, Sun, Moon } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth.ts'
import { ACCENT_OPTIONS, useThemeStore } from '@/stores/theme.ts'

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
</script>

<template>
  <header class="h-16 bg-white/78 dark:bg-slate-900/78 backdrop-blur-xl border-b border-slate-200/80 dark:border-slate-800/80 px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30 transition-colors">
    <div class="flex items-center gap-3 min-w-0">
      <button
        type="button"
        class="lg:hidden p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"
        @click="emit('toggleSidebar')"
      >
        <Menu class="w-5 h-5" />
      </button>
      <h1 class="text-base sm:text-lg font-extrabold text-slate-900 dark:text-slate-100 tracking-tight truncate">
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

      <!-- 主题配色一键切换 -->
      <div
        class="inline-flex items-center gap-1.5 px-2 py-1.5 rounded-xl border border-slate-200/85 dark:border-slate-700/80 bg-slate-50/85 dark:bg-slate-800/75"
        title="切换控制台主题色"
      >
        <button
          v-for="opt in ACCENT_OPTIONS"
          :key="opt.id"
          type="button"
          class="w-3.5 h-3.5 rounded-full transition-all cursor-pointer"
          :class="themeStore.accent === opt.id
            ? 'scale-115 ring-2 ring-offset-2 ring-slate-400/70 dark:ring-slate-300/70 dark:ring-offset-slate-900'
            : 'opacity-65 hover:opacity-100 hover:scale-110'"
          :style="{ backgroundColor: opt.swatch }"
          :title="`主题色：${opt.label}`"
          @click="themeStore.setAccent(opt.id)"
        />
      </div>

      <!-- 白天 / 夜间模式切换按钮 -->
      <button
        type="button"
        class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-slate-200/90 dark:border-slate-700/80 bg-slate-50/90 dark:bg-slate-800/80 text-xs font-medium text-slate-700 dark:text-slate-200 hover:border-brand-300 dark:hover:border-brand-400/50 hover:text-brand-600 dark:hover:text-brand-300 transition-all cursor-pointer"
        :title="themeStore.isDark ? '当前为夜间模式，点击切换为白天模式' : '当前为白天模式，点击切换为夜间模式'"
        @click="themeStore.toggleTheme()"
      >
        <Sun v-if="themeStore.isDark" class="w-3.5 h-3.5 text-amber-400 shrink-0" />
        <Moon v-else class="w-3.5 h-3.5 text-brand-600 shrink-0" />
        <span class="hidden sm:inline">{{ themeStore.isDark ? '夜间' : '白天' }}</span>
      </button>

      <button
        type="button"
        :disabled="refreshing"
        class="p-2 text-slate-500 hover:text-brand-600 dark:text-slate-400 dark:hover:text-brand-300 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-xl transition-all cursor-pointer disabled:opacity-50"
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
        class="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200 bg-slate-100 dark:bg-slate-800 hover:bg-slate-200/80 dark:hover:bg-slate-700 rounded-xl transition-colors cursor-pointer"
        @click="emit('openTokenModal')"
      >
        <Key class="w-3.5 h-3.5 text-slate-500 dark:text-slate-400" />
        <span class="hidden sm:inline">密码设置</span>
        <span class="sm:hidden">密码</span>
      </button>
    </div>
  </header>
</template>
