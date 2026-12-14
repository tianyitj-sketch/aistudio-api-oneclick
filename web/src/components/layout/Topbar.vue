<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { Menu, Key, RefreshCw, ShieldAlert, ShieldCheck, Clock3, Eye, EyeOff } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth.ts'
import { useThemeStore } from '@/stores/theme.ts'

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

// Live 16:00 Beijing Time Gemini Quota Reset Countdown
const now = ref(new Date())
let timer: ReturnType<typeof setInterval> | null = null

const quotaResetCountdown = computed(() => {
  const bjOffsetMs = 8 * 3600_000
  const bjNow = new Date(now.value.getTime() + bjOffsetMs)
  const bjTarget = new Date(bjNow.getTime())
  bjTarget.setUTCHours(16, 0, 0, 0)
  if (bjNow.getTime() >= bjTarget.getTime()) {
    bjTarget.setUTCDate(bjTarget.getUTCDate() + 1)
  }
  const diffSec = Math.max(0, Math.floor((bjTarget.getTime() - bjNow.getTime()) / 1000))
  const h = Math.floor(diffSec / 3600)
  const m = Math.floor((diffSec % 3600) / 60)
  const s = diffSec % 60
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
})

const watermarkLabel = computed(() => {
  if (themeStore.watermarkMode === 'clear') return '水印：开'
  if (themeStore.watermarkMode === 'soft') return '水印：极淡'
  return '水印：关'
})

onMounted(() => {
  timer = setInterval(() => {
    now.value = new Date()
  }, 1000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<template>
  <header
    class="h-16 backdrop-blur-xl border-b px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30 transition-colors"
    :style="{
      backgroundColor: 'var(--ed-glass)',
      borderColor: 'var(--ed-border)',
    }"
  >
    <div class="flex items-center gap-3 min-w-0">
      <button
        type="button"
        class="lg:hidden p-2 rounded-xl transition-opacity hover:opacity-80 cursor-pointer"
        style="color: var(--ed-ink)"
        @click="emit('toggleSidebar')"
      >
        <Menu class="w-5 h-5" />
      </button>
      <h1 class="ed-serif text-lg sm:text-xl font-bold tracking-tight truncate" style="color: var(--ed-ink)">
        {{ title }}
      </h1>
    </div>

    <div class="flex items-center gap-2 sm:gap-2.5 shrink-0">
      <!-- 16:00 Quota Reset Countdown -->
      <div
        class="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-mono font-bold tabular-nums whitespace-nowrap shrink-0"
        :style="{
          backgroundColor: 'var(--ed-accent-soft)',
          color: 'var(--ed-accent)',
        }"
        title="北京时间每日 16:00 刷新 Gemini 额度"
      >
        <Clock3 class="w-3 h-3 shrink-0" />
        <span>16:00 重置</span>
        <span>{{ quotaResetCountdown }}</span>
      </div>

      <!-- Auth State Badge -->
      <div
        v-if="!authStore.authEnabled"
        class="hidden xl:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-500/12 border border-amber-500/30 text-[11px] font-medium text-amber-700 dark:text-amber-300 whitespace-nowrap shrink-0"
        title="服务端未设置 AISTUDIO_WEB_PASSWORD，当前处于免密公开访问模式"
      >
        <ShieldAlert class="w-3.5 h-3.5 shrink-0" />
        <span>免密模式</span>
      </div>
      <div
        v-else
        class="hidden xl:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/12 border border-emerald-500/30 text-[11px] font-medium text-emerald-700 dark:text-emerald-300 whitespace-nowrap shrink-0"
        title="服务端已启用 AISTUDIO_WEB_PASSWORD 控制台鉴权"
      >
        <ShieldCheck class="w-3.5 h-3.5 shrink-0" />
        <span>鉴权已启用</span>
      </div>

      <!-- Watermark Toggle -->
      <button
        type="button"
        class="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-[11px] font-semibold cursor-pointer transition-opacity hover:opacity-85 whitespace-nowrap shrink-0"
        :style="{
          backgroundColor: 'var(--ed-chip)',
          borderColor: 'var(--ed-border)',
          color: 'var(--ed-muted)',
        }"
        title="切换右上角淡雅水印（开 / 极淡 / 关）"
        @click="themeStore.cycleWatermark()"
      >
        <Eye v-if="themeStore.watermarkMode !== 'off'" class="w-3 h-3" style="color: var(--ed-accent)" />
        <EyeOff v-else class="w-3 h-3" />
        <span>{{ watermarkLabel }}</span>
      </button>

      <!-- Quick AI-Girl Theme Switcher Pill -->
      <button
        type="button"
        class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-[11px] font-bold cursor-pointer transition-opacity hover:opacity-85 whitespace-nowrap shrink-0"
        :style="{
          backgroundColor: 'var(--ed-card)',
          borderColor: 'var(--ed-border)',
          color: 'var(--ed-ink)',
        }"
        title="点击切换下一位 AI 娘主题（共 8 套一娘一色）"
        @click="themeStore.nextGirl()"
      >
        <span
          class="w-2 h-2 rounded-full shrink-0"
          :style="{ backgroundColor: themeStore.activeGirl.dotColor }"
        />
        <span class="hidden sm:inline">{{ themeStore.activeGirl.name }}</span>
        <span class="sm:hidden">{{ themeStore.activeGirl.no }}/08</span>
      </button>

      <!-- Refresh Button -->
      <button
        type="button"
        :disabled="refreshing"
        class="p-2 rounded-full border transition-opacity hover:opacity-80 cursor-pointer disabled:opacity-50 shrink-0"
        :style="{
          backgroundColor: 'var(--ed-chip)',
          borderColor: 'var(--ed-border)',
          color: 'var(--ed-ink)',
        }"
        title="刷新数据"
        @click="emit('refresh')"
      >
        <RefreshCw
          class="w-3.5 h-3.5 transition-transform"
          :class="{ 'animate-spin': refreshing }"
          :style="refreshing ? { color: 'var(--ed-accent)' } : {}"
        />
      </button>

      <!-- Password Button -->
      <button
        v-if="authStore.authEnabled"
        type="button"
        class="flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold rounded-full transition-opacity hover:opacity-90 cursor-pointer whitespace-nowrap shrink-0"
        :style="{
          backgroundColor: 'var(--ed-btn-bg)',
          color: 'var(--ed-btn-ink)',
        }"
        @click="emit('openTokenModal')"
      >
        <Key class="w-3.5 h-3.5" />
        <span class="hidden sm:inline">密码</span>
      </button>
    </div>
  </header>
</template>
