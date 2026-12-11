<script setup lang="ts">
import { LayoutDashboard, Users, Sliders, Key, LogOut, KeyRound, Terminal, Sparkles } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth.ts'
import { useRouter, useRoute } from 'vue-router'
import { useSystemHealth } from '@/composables/useSystemHealth.ts'

defineProps<{
  open: boolean
}>()

const emit = defineEmits<{
  'update:open': [val: boolean]
  openTokenModal: []
}>()

const authStore = useAuthStore()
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
    class="fixed inset-0 z-40 bg-slate-950/45 backdrop-blur-xs lg:hidden transition-opacity"
    @click="emit('update:open', false)"
  />

  <!-- Sidebar -->
  <aside
    :class="[
      'fixed top-0 bottom-0 left-0 z-40 w-64 bg-white/88 dark:bg-slate-900/90 backdrop-blur-xl border-r border-slate-200/80 dark:border-slate-800/80 flex flex-col transition-transform duration-200 ease-in-out lg:translate-x-0',
      open ? 'translate-x-0 shadow-2xl lg:shadow-none' : '-translate-x-full',
    ]"
  >
    <!-- Logo Header -->
    <div class="h-16 px-5 border-b border-slate-100/90 dark:border-slate-800/80 flex items-center gap-3">
      <div class="relative w-9 h-9 rounded-xl bg-gradient-to-br from-brand-500 via-brand-600 to-sky-500 text-white font-bold text-sm flex items-center justify-center shadow-md shadow-brand-500/30 ring-1 ring-white/25">
        <Sparkles class="w-4 h-4" />
      </div>
      <div class="flex flex-col min-w-0">
        <span class="font-extrabold text-sm text-slate-900 dark:text-slate-100 leading-tight tracking-tight truncate">
          AI Studio Proxy
        </span>
        <span class="text-[10px] font-mono text-slate-400 tracking-wide">
          Multi-Account Gateway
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
            ? 'bg-gradient-to-r from-brand-50 via-brand-50/80 to-sky-50/70 dark:from-brand-500/20 dark:via-brand-500/12 dark:to-sky-500/10 text-brand-700 dark:text-brand-300 font-semibold ring-1 ring-brand-200/80 dark:ring-brand-400/30 shadow-2xs'
            : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100/80 dark:hover:bg-slate-800/70 hover:text-slate-900 dark:hover:text-white',
        ]"
        @click="handleNav(item.path)"
      >
        <span
          v-if="route.path === item.path"
          class="absolute left-0 top-2 bottom-2 w-1 rounded-r-full bg-gradient-to-b from-brand-500 to-sky-500"
        />
        <component
          :is="item.icon"
          class="w-4 h-4 shrink-0 transition-transform duration-150 group-hover:scale-105"
          :class="route.path === item.path ? 'text-brand-600 dark:text-brand-400' : 'text-slate-400 group-hover:text-slate-600 dark:group-hover:text-slate-200'"
        />
        <span>{{ item.name }}</span>
      </button>
    </nav>

    <!-- Footer Status / Action -->
    <div class="p-3 border-t border-slate-100/90 dark:border-slate-800/80 flex flex-col gap-2">
      <button
        v-if="authStore.authEnabled"
        type="button"
        class="w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-100/90 dark:hover:bg-slate-800/80 transition-colors cursor-pointer"
        @click="emit('openTokenModal')"
      >
        <div class="flex items-center gap-2">
          <Key class="w-4 h-4 text-slate-400" />
          <span>控制台密码设置</span>
        </div>
        <span class="text-[10px] text-slate-400 font-mono">配置</span>
      </button>

      <div class="flex items-center justify-between px-3 py-2.5 bg-slate-50/90 dark:bg-slate-800/70 border border-slate-200/60 dark:border-slate-700/60 rounded-xl text-xs">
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
          <span class="font-semibold text-slate-700 dark:text-slate-200">
            {{ healthState === 'online' ? '系统在线' : healthState === 'offline' ? '服务离线' : '探测中' }}
          </span>
        </div>

        <button
          v-if="authStore.authEnabled"
          type="button"
          class="text-slate-400 hover:text-rose-600 dark:hover:text-rose-400 transition-colors p-1 rounded-lg hover:bg-slate-200/70 dark:hover:bg-slate-700/70 cursor-pointer"
          title="退出登录"
          @click="handleLogout"
        >
          <LogOut class="w-4 h-4" />
        </button>
      </div>
    </div>
  </aside>
</template>
