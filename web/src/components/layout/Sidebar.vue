<script setup lang="ts">
import { LayoutDashboard, Users, Sliders, Key, LogOut, KeyRound, Terminal, Compass, RotateCw } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth.ts'
import { useRouter, useRoute } from 'vue-router'
import { useSystemHealth } from '@/composables/useSystemHealth.ts'
import { useThemeStore } from '@/stores/theme.ts'

defineProps<{
  open: boolean
}>()

const emit = defineEmits<{
  'update:open': [val: boolean]
  openTokenModal: []
}>()

const authStore = useAuthStore()
const themeStore = useThemeStore()
const router = useRouter()
const route = useRoute()
const { state: healthState } = useSystemHealth(15000)

const navItems = [
  { name: '模型额度总览', path: '/', icon: LayoutDashboard },
  { name: '账号与号池', path: '/accounts', icon: Users },
  { name: 'Cookie 续期', path: '/cookies', icon: KeyRound },
  { name: '代理节点', path: '/proxy', icon: Compass },
  { name: '日志与报错', path: '/diagnostics', icon: Terminal },
  { name: '系统配置', path: '/settings', icon: Sliders },
]

function handleNav(path: string) {
  router.push(path)
  emit('update:open', false)
}

function handleLogout() {
  authStore.logout()
  router.push('/login')
}
</script>

<template>
  <!-- Mobile Backdrop -->
  <div
    v-if="open"
    class="fixed inset-0 z-40 bg-black/45 backdrop-blur-xs lg:hidden transition-opacity"
    @click="emit('update:open', false)"
  />

  <!-- Tokyo Editorial Sidebar -->
  <aside
    :class="[
      'fixed top-0 bottom-0 left-0 z-40 w-64 border-r backdrop-blur-xl flex flex-col transition-all duration-300 ease-in-out lg:translate-x-0 select-none',
      open ? 'translate-x-0 shadow-2xl lg:shadow-none' : '-translate-x-full',
    ]"
    :style="{
      backgroundColor: 'var(--ed-sidebar-bg)',
      borderColor: 'var(--ed-border)',
      color: 'var(--ed-ink)',
    }"
  >
    <!-- Brand Masthead (Unified AI Studio Star SVG matching Sleepless Hub) -->
    <div
      class="h-16 px-5 flex items-center gap-3 border-b"
      :style="{ borderColor: 'var(--ed-border)' }"
    >
      <div
        class="w-9 h-9 rounded-xl flex items-center justify-center shrink-0 border transition-colors"
        :style="{
          backgroundColor: 'var(--ed-accent-soft)',
          borderColor: 'var(--ed-border)',
          color: 'var(--ed-accent)',
        }"
      >
        <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none">
          <circle
            cx="12"
            cy="12"
            r="9"
            stroke="currentColor"
            stroke-opacity="0.32"
            stroke-width="1.5"
            stroke-dasharray="3 2.5"
          />
          <path
            d="M12 3.6c.75 4.2 4.2 7.65 8.4 8.4-4.2.75-7.65 4.2-8.4 8.4-.75-4.2-4.2-7.65-8.4-8.4 4.2-.75 7.65-4.2 8.4-8.4Z"
            fill="currentColor"
          />
        </svg>
      </div>
      <div class="flex flex-col min-w-0">
        <span class="ed-serif font-bold text-[15.5px] leading-tight tracking-wide truncate" style="color: var(--ed-ink)">
          AI Studio
        </span>
        <span class="text-[10px] font-mono tracking-[0.18em] uppercase" style="color: var(--ed-subtle)">
          ZNAS GATEWAY
        </span>
      </div>
    </div>

    <!-- Nav Items -->
    <nav class="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
      <button
        v-for="item in navItems"
        :key="item.path"
        type="button"
        class="group relative w-full flex items-center justify-between gap-2.5 px-3.5 py-2.5 rounded-xl text-[13.5px] transition-all text-left cursor-pointer border"
        :style="route.path === item.path
          ? {
            backgroundColor: 'var(--ed-card)',
            borderColor: 'var(--ed-border)',
            color: 'var(--ed-accent)',
            fontWeight: 700,
          }
          : {
            backgroundColor: 'transparent',
            borderColor: 'transparent',
            color: 'var(--ed-muted)',
            fontWeight: 500,
          }"
        @click="handleNav(item.path)"
      >
        <span class="flex items-center gap-3 min-w-0">
          <component
            :is="item.icon"
            class="w-4 h-4 shrink-0 transition-transform duration-150 group-hover:scale-105"
            :style="{ color: route.path === item.path ? 'var(--ed-accent)' : 'var(--ed-subtle)' }"
          />
          <span class="truncate">{{ item.name }}</span>
        </span>
        <span
          v-if="route.path === item.path"
          class="w-1.5 h-1.5 rounded-full shrink-0"
          :style="{ backgroundColor: 'var(--ed-accent)' }"
        />
      </button>
    </nav>

    <!-- Footer: AI-Girl 「一娘一色」 Switcher + Password + Health -->
    <div
      class="p-3 border-t flex flex-col gap-2"
      :style="{ borderColor: 'var(--ed-border)' }"
    >
      <!-- 8 AI-Girl One-Click Theme Switcher -->
      <button
        type="button"
        class="w-full px-3 py-2.5 rounded-xl border text-left transition-opacity hover:opacity-90 cursor-pointer flex items-center justify-between gap-2"
        :style="{
          backgroundColor: 'var(--ed-card)',
          borderColor: 'var(--ed-border)',
        }"
        title="点击切换下一位 AI 娘与整站「一娘一色」主题（共 8 套）"
        @click="themeStore.nextGirl()"
      >
        <div class="flex items-center gap-2 min-w-0">
          <span
            class="w-2.5 h-2.5 rounded-full shrink-0"
            :style="{ backgroundColor: themeStore.activeGirl.dotColor }"
          />
          <div class="min-w-0 leading-tight">
            <div class="ed-serif text-xs font-bold truncate" style="color: var(--ed-ink)">
              {{ themeStore.activeGirl.name }}
            </div>
            <div class="text-[10px] truncate" style="color: var(--ed-muted)">
              {{ themeStore.activeGirl.themeName }} · {{ themeStore.activeGirl.no }}/08
            </div>
          </div>
        </div>
        <RotateCw class="w-3.5 h-3.5 shrink-0 opacity-65" style="color: var(--ed-accent)" />
      </button>

      <button
        v-if="authStore.authEnabled"
        type="button"
        class="w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs font-medium transition-opacity hover:opacity-85 cursor-pointer"
        :style="{ color: 'var(--ed-muted)' }"
        @click="emit('openTokenModal')"
      >
        <div class="flex items-center gap-2">
          <Key class="w-3.5 h-3.5" style="color: var(--ed-subtle)" />
          <span>控制台密码设置</span>
        </div>
        <span class="text-[10px] font-mono" style="color: var(--ed-subtle)">配置</span>
      </button>

      <div
        class="flex items-center justify-between px-3 py-2.5 rounded-xl text-xs border"
        :style="{
          backgroundColor: 'var(--ed-chip)',
          borderColor: 'var(--ed-border)',
        }"
      >
        <div class="flex items-center gap-2">
          <span class="relative flex h-2.5 w-2.5">
            <span
              v-if="healthState === 'online' || healthState === 'checking'"
              class="animate-ping absolute inline-flex h-full w-full rounded-full opacity-60"
              :class="healthState === 'online' ? 'bg-emerald-400' : 'bg-amber-400'"
            />
            <span
              class="relative inline-flex rounded-full h-2.5 w-2.5"
              :class="{
                'bg-emerald-500': healthState === 'online',
                'bg-rose-500': healthState === 'offline',
                'bg-amber-400': healthState === 'checking',
              }"
            />
          </span>
          <div class="leading-tight">
            <div class="font-bold text-[11px]" style="color: var(--ed-ink)">
              {{ healthState === 'online' ? '系统在线' : healthState === 'offline' ? '服务离线' : '探测中' }}
            </div>
            <div class="text-[9.5px] font-mono" style="color: var(--ed-subtle)">
              {{ themeStore.isDark ? 'NIGHT EDITORIAL' : 'DAY EDITORIAL' }}
            </div>
          </div>
        </div>

        <button
          v-if="authStore.authEnabled"
          type="button"
          class="hover:text-rose-500 transition-colors p-1 rounded-lg cursor-pointer"
          style="color: var(--ed-subtle)"
          title="退出登录"
          @click="handleLogout"
        >
          <LogOut class="w-4 h-4" />
        </button>
      </div>
    </div>
  </aside>
</template>
