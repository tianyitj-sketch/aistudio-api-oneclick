<script setup lang="ts">
import type { CookieGroup } from './useCookieGroups.ts'
import { formatDate } from '@/utils/format.ts'
import {
  Cookie,
  ChevronDown,
  ChevronRight,
  FolderMinus,
} from 'lucide-vue-next'

defineProps<{
  group: CookieGroup
  collapsed: boolean
}>()

const emit = defineEmits<{
  toggle: []
  deleteGroup: []
}>()
</script>

<template>
  <div class="transition-colors">
    <!-- Level 1: Cookie Credential Parent Node -->
    <div
      class="px-5 py-3.5 flex items-center justify-between gap-3 cursor-pointer select-none transition-colors border-b border-slate-200/70 dark:border-cyan-400/15"
      :class="group.hasActive
        ? 'bg-sky-50/70 hover:bg-sky-50 dark:bg-cyan-950/30 dark:hover:bg-cyan-950/45'
        : 'bg-white/60 hover:bg-slate-50/80 dark:bg-slate-900/60 dark:hover:bg-slate-800/70'"
      @click="emit('toggle')"
    >
      <div class="flex items-center gap-3 min-w-0">
        <!-- Expand Chevron -->
        <button
          type="button"
          class="p-1 rounded-md text-slate-400 hover:text-slate-700 dark:hover:text-cyan-300 hover:bg-slate-200/60 dark:hover:bg-slate-800 transition-colors cursor-pointer"
        >
          <ChevronDown v-if="!collapsed" class="w-4 h-4" />
          <ChevronRight v-else class="w-4 h-4" />
        </button>

        <!-- Cookie Icon -->
        <div
          class="w-8 h-8 rounded-xl flex items-center justify-center shrink-0 shadow-xs"
          :class="group.hasActive
            ? 'bg-gradient-to-br from-sky-500 to-indigo-600 dark:from-cyan-500 dark:to-indigo-600 text-white'
            : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'"
        >
          <Cookie class="w-4 h-4" />
        </div>

        <!-- Group Info -->
        <div class="min-w-0 flex-1">
          <div class="flex items-center gap-2 flex-wrap">
            <span class="font-bold text-slate-900 dark:text-white text-xs tracking-tight break-all">
              {{ group.name }}
            </span>
            <span
              v-if="group.browserName"
              class="px-2 py-0.5 text-[10px] font-semibold rounded-full bg-sky-100/80 text-sky-700 border border-sky-200 dark:bg-cyan-500/15 dark:text-cyan-200 dark:border-cyan-400/35"
            >
              {{ group.browserName }}
            </span>
            <span class="text-[11px] font-mono text-slate-500 dark:text-slate-400">
              ({{ group.accounts.length }} 个子账号)
            </span>
            <span
              v-if="group.hasActive"
              class="px-2 py-0.5 text-[10px] font-bold rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-500/18 dark:text-emerald-300 dark:border-emerald-400/40"
            >
              当前激活
            </span>
          </div>
          <div class="text-[11px] text-slate-500 dark:text-slate-400 font-mono flex items-center gap-2 mt-0.5">
            <span>导入时间: {{ formatDate(group.createdAt) }}</span>
            <span>·</span>
            <span
              class="truncate max-w-[160px]"
              :title="group.id"
            >会话指纹: {{ String(group.id || '').replace(/^cookie_/, '') }}</span>
          </div>
        </div>
      </div>

      <!-- Group Summary & Group Actions -->
      <div
        class="flex items-center gap-3 shrink-0"
        @click.stop
      >
        <div class="hidden sm:flex items-center gap-2.5 text-xs font-mono">
          <span
            class="text-slate-600 dark:text-slate-300"
            :title="`历史累计调用: ${group.totalRequests} 次`"
          >
            今日调用: <strong class="text-slate-900 dark:text-white">{{ group.todayRequests }}</strong>
          </span>
          <span class="text-slate-300 dark:text-slate-700">|</span>
          <span
            :class="group.todayRateLimited > 0
              ? 'text-rose-600 dark:text-rose-300 font-bold'
              : 'text-slate-400 dark:text-slate-400'"
            :title="`历史累计 429: ${group.totalRateLimited} 次（16:00 自动重置今日计数）`"
          >
            今日 429: {{ group.todayRateLimited }}
          </span>
        </div>

        <button
          type="button"
          class="flex items-center gap-1 px-2.5 py-1 text-[11px] font-medium rounded-lg border transition-colors cursor-pointer border-slate-200/80 text-slate-600 hover:text-rose-600 hover:bg-rose-50 hover:border-rose-200 dark:border-rose-400/25 dark:text-rose-300 dark:bg-rose-500/10 dark:hover:bg-rose-500/20"
          title="删除整份 Cookie 及其下所有子账号"
          @click="emit('deleteGroup')"
        >
          <FolderMinus class="w-3.5 h-3.5" />
          <span class="hidden md:inline">删除整组</span>
        </button>
      </div>
    </div>

    <!-- Level 2: Sub-Accounts Container（纯净深空/冰川底，彻底消灭发灰水泥板） -->
    <div
      v-if="!collapsed"
      class="bg-slate-50/55 dark:bg-[#060a14]/75 px-4 sm:px-5 py-3.5"
    >
      <div class="space-y-2.5">
        <slot />
      </div>
    </div>
  </div>
</template>
