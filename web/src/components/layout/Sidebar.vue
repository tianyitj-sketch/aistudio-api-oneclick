<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { LayoutDashboard, Users, Sliders, Key, LogOut, KeyRound, Terminal, Compass, RotateCw, Eye, EyeOff } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth.ts'
import { useRouter, useRoute } from 'vue-router'
import { useSystemHealth } from '@/composables/useSystemHealth.ts'
import { useThemeStore } from '@/stores/theme.ts'

defineProps<{
  open: boolean
  refreshing?: boolean
}>()

const emit = defineEmits<{
  'update:open': [val: boolean]
  openTokenModal: []
  refresh: []
}>()

const authStore = useAuthStore()
const themeStore = useThemeStore()
const router = useRouter()
const route = useRoute()
const { state: healthState } = useSystemHealth(15000)

const coreNav = [
  { name: '模型额度总览', path: '/', icon: LayoutDashboard },
  { name: '账号与号池', path: '/accounts', icon: Users },
  { name: 'Cookie 续期', path: '/cookies', icon: KeyRound },
]

const systemNav = [
  { name: '代理节点', path: '/proxy', icon: Compass },
  { name: '日志与报错', path: '/diagnostics', icon: Terminal },
  { name: '系统配置', path: '/settings', icon: Sliders },
]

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

function handleNav(path: string) {
  router.push(path)
  emit('update:open', false)
}

function handleLogout() {
  authStore.logout()
  router.push('/login')
}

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
  <!-- Mobile Backdrop -->
  <div
    v-if="open"
    class="fixed inset-0 z-40 bg-black/45 backdrop-blur-xs lg:hidden transition-opacity"
    @click="emit('update:open', false)"
  />

  <!-- Tokyo Editorial Sidebar (236px) -->
  <aside
    :class="[
      'fixed top-0 bottom-0 left-0 z-40 w-[236px] border-r backdrop-blur-xl flex flex-col justify-between p-4 transition-all duration-300 ease-in-out lg:sticky lg:top-0 lg:h-screen lg:shrink-0 lg:translate-x-0 select-none',
      open ? 'translate-x-0 shadow-2xl lg:shadow-none' : '-translate-x-full',
    ]"
    :style="{
      backgroundColor: 'var(--ed-sidebar-bg)',
      borderColor: 'var(--ed-border)',
      color: 'var(--ed-ink)',
    }"
  >
    <div class="space-y-6 overflow-y-auto">
      <!-- Brand Masthead -->
      <div class="flex items-center gap-2.5 px-2 pt-0.5">
        <div
          class="w-8 h-8 rounded-xl flex items-center justify-center shrink-0 border transition-colors"
          :style="{
            backgroundColor: 'var(--ed-accent-soft)',
            borderColor: 'var(--ed-border)',
            color: 'var(--ed-accent)',
          }"
        >
          <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none">
            <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-opacity="0.32" stroke-width="1.6" stroke-dasharray="3 2.5" />
            <path d="M12 3.6c.75 4.2 4.2 7.65 8.4 8.4-4.2.75-7.65 4.2-8.4 8.4-.75-4.2-4.2-7.65-8.4-8.4 4.2-.75 7.65-4.2 8.4-8.4Z" fill="currentColor" />
          </svg>
        </div>
        <div class="min-w-0">
          <div class="ed-serif font-bold text-[15px] leading-tight tracking-wide truncate" style="color: var(--ed-ink)">
            AI Studio
          </div>
          <div class="text-[9.5px] font-mono tracking-[0.18em] uppercase" style="color: var(--ed-subtle)">
            ZNAS GATEWAY
          </div>
        </div>
      </div>

      <!-- Grouped Navigation -->
      <div class="space-y-4">
        <div>
          <div class="px-2.5 mb-1.5 text-[10px] font-bold tracking-[0.2em] uppercase opacity-50" style="color: var(--ed-muted)">
            CORE · 核心
          </div>
          <nav class="space-y-0.5">
            <button
              v-for="item in coreNav"
              :key="item.path"
              type="button"
              class="w-full flex items-center justify-between gap-2 px-3 py-2 rounded-xl text-[13px] transition-all text-left cursor-pointer border"
              :style="route.path === item.path
                ? { backgroundColor: 'var(--ed-card)', borderColor: 'var(--ed-border)', color: 'var(--ed-accent)', fontWeight: 700 }
                : { backgroundColor: 'transparent', borderColor: 'transparent', color: 'var(--ed-muted)', fontWeight: 600 }"
              @click="handleNav(item.path)"
            >
              <span class="flex items-center gap-2.5 min-w-0">
                <component :is="item.icon" class="w-4 h-4 shrink-0" :style="{ color: route.path === item.path ? 'var(--ed-accent)' : 'var(--ed-subtle)' }" />
                <span class="truncate">{{ item.name }}</span>
              </span>
              <span v-if="route.path === item.path" class="w-1.5 h-1.5 rounded-full shrink-0" :style="{ backgroundColor: 'var(--ed-accent)' }" />
            </button>
          </nav>
        </div>

        <div>
          <div class="px-2.5 mb-1.5 text-[10px] font-bold tracking-[0.2em] uppercase opacity-50" style="color: var(--ed-muted)">
            SYSTEM · 运维
          </div>
          <nav class="space-y-0.5">
            <button
              v-for="item in systemNav"
              :key="item.path"
              type="button"
              class="w-full flex items-center justify-between gap-2 px-3 py-2 rounded-xl text-[13px] transition-all text-left cursor-pointer border"
              :style="route.path === item.path
                ? { backgroundColor: 'var(--ed-card)', borderColor: 'var(--ed-border)', color: 'var(--ed-accent)', fontWeight: 700 }
                : { backgroundColor: 'transparent', borderColor: 'transparent', color: 'var(--ed-muted)', fontWeight: 600 }"
              @click="handleNav(item.path)"
            >
              <span class="flex items-center gap-2.5 min-w-0">
                <component :is="item.icon" class="w-4 h-4 shrink-0" :style="{ color: route.path === item.path ? 'var(--ed-accent)' : 'var(--ed-subtle)' }" />
                <span class="truncate">{{ item.name }}</span>
              </span>
              <span v-if="route.path === item.path" class="w-1.5 h-1.5 rounded-full shrink-0" :style="{ backgroundColor: 'var(--ed-accent)' }" />
            </button>
          </nav>
        </div>
      </div>
    </div>

    <!-- Bottom Compact Status + AI-Girl Switcher -->
    <div class="space-y-2 pt-3 border-t" :style="{ borderColor: 'var(--ed-border)' }">
      <!-- Online Status & 16:00 Countdown -->
      <div
        class="rounded-xl px-3 py-2.5 space-y-1.5 text-[11px] border"
        :style="{ backgroundColor: 'var(--ed-chip)', borderColor: 'var(--ed-border)' }"
      >
        <div class="flex items-center justify-between">
          <span class="inline-flex items-center gap-1.5 font-bold" :style="{ color: healthState === 'offline' ? '#9e3643' : 'var(--ed-accent)' }">
            <span
              class="w-1.5 h-1.5 rounded-full"
              :style="{ backgroundColor: healthState === 'offline' ? '#9e3643' : 'var(--ed-accent)' }"
            />
            <span>{{ healthState === 'online' ? '系统在线' : healthState === 'offline' ? '服务离线' : '探测中' }}</span>
          </span>
          <div class="flex items-center gap-1">
            <button
              v-if="authStore.authEnabled"
              type="button"
              class="p-0.5 rounded hover:opacity-80 cursor-pointer"
              style="color: var(--ed-subtle)"
              title="控制台密码设置"
              @click="emit('openTokenModal')"
            >
              <Key class="w-3.5 h-3.5" />
            </button>
            <button
              v-if="authStore.authEnabled"
              type="button"
              class="p-0.5 rounded hover:opacity-80 cursor-pointer"
              style="color: var(--ed-subtle)"
              title="退出登录"
              @click="handleLogout"
            >
              <LogOut class="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
        <div class="flex items-center justify-between font-mono text-[10.5px]" style="color: var(--ed-muted)">
          <span>16:00 重置</span>
          <span class="font-bold tabular-nums" style="color: var(--ed-ink)">{{ quotaResetCountdown }}</span>
        </div>
      </div>

      <!-- AI-Girl Switcher + Watermark Toggle Row -->
      <div class="flex items-center gap-1.5">
        <button
          type="button"
          class="flex-1 min-w-0 px-2.5 py-2 rounded-xl border text-left transition-opacity hover:opacity-90 cursor-pointer flex items-center justify-between gap-1.5"
          :style="{ backgroundColor: 'var(--ed-card)', borderColor: 'var(--ed-border)' }"
          title="点击切换下一位 AI 娘与整站「一娘一色」主题（共 8 套）"
          @click="themeStore.nextGirl()"
        >
          <span class="inline-flex items-center gap-1.5 min-w-0">
            <span class="w-2 h-2 rounded-full shrink-0" :style="{ backgroundColor: themeStore.activeGirl.dotColor }" />
            <span class="text-[11px] font-bold truncate" style="color: var(--ed-ink)">
              {{ themeStore.activeGirl.themeName }}
            </span>
          </span>
          <RotateCw class="w-3 h-3 shrink-0 opacity-55" style="color: var(--ed-accent)" />
        </button>

        <button
          type="button"
          class="p-2 rounded-xl border cursor-pointer transition-opacity hover:opacity-85 shrink-0"
          :style="{ backgroundColor: 'var(--ed-card)', borderColor: 'var(--ed-border)', color: themeStore.watermarkMode === 'off' ? 'var(--ed-subtle)' : 'var(--ed-accent)' }"
          :title="themeStore.watermarkMode === 'off' ? '显示右上角淡雅水印' : '调整/隐藏右上角淡雅水印'"
          @click="themeStore.cycleWatermark()"
        >
          <Eye v-if="themeStore.watermarkMode !== 'off'" class="w-3.5 h-3.5" />
          <EyeOff v-else class="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  </aside>
</template>
