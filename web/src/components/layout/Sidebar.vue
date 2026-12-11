<script setup lang="ts">
import { LayoutDashboard, Users, Sliders, Key, LogOut, KeyRound, Terminal, Sparkles, Compass } from 'lucide-vue-next'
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
  {
    name: '模型额度总览',
    path: '/',
    icon: LayoutDashboard,
  },
  {
    name: '账号与号池',
    path: '/accounts',
    icon: Users,
  },
  {
    name: 'Cookie 续期',
    path: '/cookies',
    icon: KeyRound,
  },
  {
    name: '代理节点',
    path: '/proxy',
    icon: Compass,
  },
  {
    name: '日志与报错',
    path: '/diagnostics',
    icon: Terminal,
  },
  {
    name: '系统配置',
    path: '/settings',
    icon: Sliders,
  },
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
    class="fixed inset-0 z-40 bg-slate-950/55 backdrop-blur-xs lg:hidden transition-opacity"
    @click="emit('update:open', false)"
  />

  <!-- Sidebar：白天 B 冰川毛玻璃侧边栏 / 夜晚 A 深空赛博侧边栏 -->
  <aside
    :class="[
      'fixed top-0 bottom-0 left-0 z-40 w-64 backdrop-blur-2xl flex flex-col transition-all duration-200 ease-in-out lg:translate-x-0',
      themeStore.isDark
        ? 'bg-[#070b16]/90 border-r border-cyan-400/20 shadow-[4px_0_30px_-14px_rgba(0,0,0,0.8)]'
        : 'bg-white/78 border-r border-white/95 shadow-[4px_0_24px_-14px_rgba(15,23,42,0.12)]',
      open ? 'translate-x-0 shadow-2xl lg:shadow-none' : '-translate-x-full',
    ]"
  >
    <!-- Logo Header -->
    <div
      class="h-16 px-5 flex items-center gap-3 border-b"
      :class="themeStore.isDark ? 'border-cyan-400/15' : 'border-slate-200/60'"
    >
      <div
        class="relative w-9 h-9 rounded-xl text-white font-black text-sm flex items-center justify-center shadow-md ring-1 ring-white/25"
        :class="themeStore.isDark
          ? 'bg-gradient-to-br from-cyan-400 via-indigo-500 to-purple-600 shadow-cyan-500/30'
          : 'bg-gradient-to-br from-sky-500 via-indigo-500 to-violet-600 shadow-indigo-500/30'"
      >
        <Sparkles class="w-4 h-4" />
      </div>
      <div class="flex flex-col min-w-0">
        <span class="font-black text-sm leading-tight tracking-tight truncate grad-title">
          AI STUDIO
        </span>
        <span
          class="text-[10px] font-mono tracking-widest uppercase"
          :class="themeStore.isDark ? 'text-cyan-400/85' : 'text-slate-400'"
        >
          {{ themeStore.isDark ? 'OBSIDIAN COMMAND' : 'GLACIER GATEWAY' }}
        </span>
      </div>
    </div>

    <!-- Nav Items -->
    <nav class="flex-1 px-3 py-4 space-y-1.5 overflow-y-auto">
      <button
        v-for="item in navItems"
        :key="item.path"
        type="button"
        :class="[
          'group relative w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-left cursor-pointer',
          route.path === item.path
            ? (themeStore.isDark
              ? 'bg-cyan-500/15 text-cyan-200 font-bold border border-cyan-400/40 shadow-sm shadow-cyan-500/10'
              : 'bg-gradient-to-r from-sky-500 to-indigo-600 text-white font-bold shadow-md shadow-indigo-500/25')
            : (themeStore.isDark
              ? 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-100 border border-transparent'
              : 'text-slate-600 hover:bg-white/80 hover:text-slate-900 border border-transparent'),
        ]"
        @click="handleNav(item.path)"
      >
        <span
          v-if="route.path === item.path && themeStore.isDark"
          class="absolute left-0 top-2 bottom-2 w-1 rounded-r-full bg-cyan-400"
        />
        <component
          :is="item.icon"
          class="w-4 h-4 shrink-0 transition-transform duration-150 group-hover:scale-105"
          :class="route.path === item.path
            ? (themeStore.isDark ? 'text-cyan-300' : 'text-white')
            : (themeStore.isDark ? 'text-slate-500 group-hover:text-cyan-300' : 'text-slate-400 group-hover:text-indigo-600')"
        />
        <span>{{ item.name }}</span>
      </button>
    </nav>

    <!-- Footer Status / Action -->
    <div
      class="p-3 border-t flex flex-col gap-2"
      :class="themeStore.isDark ? 'border-cyan-400/15' : 'border-slate-200/60'"
    >
      <button
        v-if="authStore.authEnabled"
        type="button"
        class="w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs font-medium transition-colors cursor-pointer"
        :class="themeStore.isDark
          ? 'text-slate-300 hover:bg-slate-800/80'
          : 'text-slate-600 hover:bg-white/80'"
        @click="emit('openTokenModal')"
      >
        <div class="flex items-center gap-2">
          <Key class="w-4 h-4 text-slate-400" />
          <span>控制台密码设置</span>
        </div>
        <span class="text-[10px] text-slate-400 font-mono">配置</span>
      </button>

      <div
        class="flex items-center justify-between px-3 py-2.5 rounded-xl text-xs border"
        :class="themeStore.isDark
          ? 'bg-slate-900/90 border-emerald-500/30'
          : 'bg-emerald-50/90 border-emerald-200/80'"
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
            <div
              class="font-bold text-[11px]"
              :class="themeStore.isDark ? 'text-emerald-300' : 'text-emerald-800'"
            >
              {{ healthState === 'online' ? '系统在线' : healthState === 'offline' ? '服务离线' : '探测中' }}
            </div>
            <div class="text-[9px] font-mono text-slate-400">
              {{ themeStore.isDark ? 'NIGHT CYBER' : 'DAY GLACIER' }}
            </div>
          </div>
        </div>

        <button
          v-if="authStore.authEnabled"
          type="button"
          class="text-slate-400 hover:text-rose-500 transition-colors p-1 rounded-lg hover:bg-slate-200/60 dark:hover:bg-slate-800 cursor-pointer"
          title="退出登录"
          @click="handleLogout"
        >
          <LogOut class="w-4 h-4" />
        </button>
      </div>
    </div>
  </aside>
</template>
