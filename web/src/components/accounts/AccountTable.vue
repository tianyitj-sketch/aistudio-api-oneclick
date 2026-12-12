<script setup lang="ts">
import { ref, computed, toRef, onMounted, onUnmounted } from 'vue'
import type { AccountWithStats } from '@/types/accounts.ts'
import { useAccountsStore } from '@/stores/accounts.ts'
import { useSystemStore } from '@/stores/system.ts'
import { useToastStore } from '@/stores/toast.ts'
import { systemApi } from '@/api/system.ts'
import { poolApi } from '@/api/pool.ts'
import { useCookieGroups, type CookieGroup } from './useCookieGroups.ts'
import CookieGroupBlock from './CookieGroupBlock.vue'
import AccountRow from './AccountRow.vue'
import {
  Cookie,
  Users,
  Search,
  Layers,
  Clock,
  Trash2,
} from 'lucide-vue-next'

const props = defineProps<{
  accounts: AccountWithStats[]
  activeId: string
}>()

const emit = defineEmits<{
  editName: [account: AccountWithStats]
}>()

const accountsStore = useAccountsStore()
const systemStore = useSystemStore()
const toast = useToastStore()

const searchKeyword = ref('')
const statusFilter = ref<'all' | 'ready' | 'limited' | 'expired'>('all')

function hasActiveCooldown(acc: AccountWithStats): boolean {
  if ((acc.cooldown_remaining || 0) > 0) return true
  const mCds = acc.model_cooldowns || {}
  return Object.values(mCds).some((v) => Number(v || 0) > 0)
}

const filteredAccounts = computed<AccountWithStats[]>(() => {
  const kw = searchKeyword.value.trim().toLowerCase()
  return props.accounts.filter((acc) => {
    const cooling = hasActiveCooldown(acc)
    if (statusFilter.value === 'expired') {
      if (!acc.session_expired) return false
    } else if (statusFilter.value === 'limited') {
      if (acc.session_expired || (acc.is_available !== false && !cooling)) return false
    } else if (statusFilter.value === 'ready') {
      if (acc.session_expired || acc.is_available === false || cooling) return false
    }

    if (!kw) return true
    const inName = (acc.name || '').toLowerCase().includes(kw)
    const inEmail = (acc.email || '').toLowerCase().includes(kw)
    const inId = acc.id.toLowerCase().includes(kw)
    const inAuthUser = `u/${acc.auth_user}`.toLowerCase().includes(kw) || acc.auth_user === kw
    const inTier = (acc.tier || 'free').toLowerCase().includes(kw)
    return inName || inEmail || inId || inAuthUser || inTier
  })
})

const browserMap = ref<Record<string, string>>({})
const { cookieGroups } = useCookieGroups(filteredAccounts, toRef(props, 'activeId'), browserMap)

async function loadBrowserMap() {
  try {
    const res = await poolApi.browsersOverview()
    browserMap.value = res.cookie_id_to_browser || {}
  } catch {
    // ignore
  }
}

const STORAGE_COLLAPSED_KEY = 'aistudio_collapsed_cookie_ids'
const collapsedCookieIds = ref<Set<string>>(new Set())

onMounted(() => {
  void loadBrowserMap()
  try {
    const raw = localStorage.getItem(STORAGE_COLLAPSED_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed)) {
        collapsedCookieIds.value = new Set(parsed)
      }
    }
  } catch {
    // ignore
  }
})

function saveCollapsedState(set: Set<string>) {
  try {
    localStorage.setItem(STORAGE_COLLAPSED_KEY, JSON.stringify(Array.from(set)))
  } catch {
    // ignore
  }
}

function isGroupCollapsed(cid: string): boolean {
  return collapsedCookieIds.value.has(cid)
}

function toggleCookieGroup(cid: string) {
  const next = new Set(collapsedCookieIds.value)
  if (next.has(cid)) {
    next.delete(cid)
  } else {
    next.add(cid)
  }
  collapsedCookieIds.value = next
  saveCollapsedState(next)
}

function expandAll() {
  collapsedCookieIds.value = new Set()
  saveCollapsedState(collapsedCookieIds.value)
}

function collapseAll() {
  collapsedCookieIds.value = new Set(cookieGroups.value.map((g) => g.id))
  saveCollapsedState(collapsedCookieIds.value)
}

const forceExpandAllModels = ref(false)

function toggleAllModels() {
  forceExpandAllModels.value = !forceExpandAllModels.value
}

const quotaResetLabel = ref('16:00 Asia/Shanghai')
const quotaNextResetAt = ref<number | null>(null)
const nowTick = ref(Date.now())
let tickTimer: number | undefined

async function loadQuotaResetInfo() {
  try {
    const info = await poolApi.quotaReset()
    quotaResetLabel.value = `${info.local_time} ${info.timezone}`
    if (info.next_reset_at) {
      const ts = Date.parse(info.next_reset_at)
      if (!Number.isNaN(ts)) quotaNextResetAt.value = ts
    } else if (typeof info.seconds_remaining === 'number') {
      quotaNextResetAt.value = Date.now() + info.seconds_remaining * 1000
    }
  } catch {
    // ignore
  }
}

const hoursUntilPacificMidnight = computed(() => {
  const target = quotaNextResetAt.value
  if (!target) return '—'
  const remainMs = Math.max(0, target - nowTick.value)
  const totalMinutes = Math.floor(remainMs / 60000)
  return `${Math.floor(totalMinutes / 60)} 小时 ${totalMinutes % 60} 分`
})

onMounted(() => {
  void loadQuotaResetInfo()
  tickTimer = window.setInterval(() => {
    nowTick.value = Date.now()
    if (Math.floor(nowTick.value / 1000) % 60 === 0) void loadQuotaResetInfo()
  }, 1000)
})

onUnmounted(() => {
  if (tickTimer) window.clearInterval(tickTimer)
})

const cleaningGhosts = ref(false)

async function handleCleanupGhosts() {
  cleaningGhosts.value = true
  try {
    const res = await systemApi.cleanupGhosts()
    if (res.cleaned_count > 0) {
      toast.success(`已清理 ${res.cleaned_count} 个已删除账号的状态残留`)
    } else {
      toast.info('未发现幽灵状态残留，凭据库与调度器完全一致')
    }
    await accountsStore.fetchAll()
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : '清理失败'
    toast.error(msg)
  } finally {
    cleaningGhosts.value = false
  }
}

async function handleDeleteAccount(acc: AccountWithStats) {
  const name = acc.name || acc.email || acc.id
  if (confirm(`确定要删除子账号 "${name}" 吗？此操作不可逆。`)) {
    await accountsStore.deleteAccount(acc.id)
  }
}

async function handleDeleteCookieGroup(group: CookieGroup) {
  if (confirm(`确定要删除该 Cookie 凭据及其关联的全部 ${group.accounts.length} 个子账号吗？`)) {
    await accountsStore.deleteCookieGroup(group.id)
  }
}

async function handleReverifyAccount(acc: AccountWithStats) {
  await systemStore.clearCooldown({ account_id: acc.id })
  await accountsStore.activateAccount(acc.id)
}

async function handleClearAccountCooldown(accountId: string) {
  await systemStore.clearCooldown({ account_id: accountId })
  await accountsStore.fetchAll()
}

async function handleClearModelCooldown(accountId: string, model: string) {
  await systemStore.clearCooldown({ account_id: accountId, model })
  await accountsStore.fetchAll()
}
</script>

<template>
  <div class="bg-white border border-slate-200/80 dark:border-cyan-400/20 rounded-2xl shadow-xs overflow-hidden space-y-0">
    <!-- Header Bar -->
    <div class="px-5 py-4 border-b border-slate-200/70 dark:border-cyan-400/15 flex flex-col gap-3 bg-white/60 dark:bg-slate-950/50">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="flex items-center gap-2">
          <Users class="w-4 h-4 text-brand-600" />
          <h3 class="font-bold text-slate-900 dark:text-white text-sm">
            已配置账号
          </h3>
          <span class="text-xs font-mono text-slate-600 dark:text-cyan-200 bg-slate-100 dark:bg-cyan-500/12 border border-slate-200 dark:border-cyan-400/30 px-2.5 py-0.5 rounded-full ml-1">
            {{ cookieGroups.length }} 组会话 · {{ filteredAccounts.length }} 个账号
          </span>
        </div>

        <div class="flex items-center gap-1.5 flex-wrap">
          <button
            type="button"
            class="px-2.5 py-1 text-xs font-medium text-slate-600 dark:text-slate-200 hover:text-slate-900 dark:hover:text-cyan-200 hover:bg-slate-100 dark:hover:bg-slate-800/80 rounded-lg transition-colors cursor-pointer flex items-center gap-1"
            title="一键展开或收起所有账号的模型独立调用统计"
            @click="toggleAllModels"
          >
            <Layers class="w-3.5 h-3.5 text-slate-500 dark:text-cyan-400" />
            <span>{{ forceExpandAllModels ? '收起模型明细' : '展开模型明细' }}</span>
          </button>

          <button
            type="button"
            class="px-2.5 py-1 text-xs font-medium text-slate-600 dark:text-slate-200 hover:text-slate-900 dark:hover:text-cyan-200 hover:bg-slate-100 dark:hover:bg-slate-800/80 rounded-lg transition-colors cursor-pointer"
            @click="expandAll"
          >
            展开全部
          </button>
          <button
            type="button"
            class="px-2.5 py-1 text-xs font-medium text-slate-600 dark:text-slate-200 hover:text-slate-900 dark:hover:text-cyan-200 hover:bg-slate-100 dark:hover:bg-slate-800/80 rounded-lg transition-colors cursor-pointer"
            @click="collapseAll"
          >
            收起全部
          </button>

          <button
            type="button"
            class="px-2.5 py-1 text-xs font-medium text-rose-600 dark:text-rose-300 hover:bg-rose-50 dark:hover:bg-rose-500/15 rounded-lg transition-colors cursor-pointer flex items-center gap-1"
            title="清除已从存储中删除但残留在调度器中的无效幽灵状态"
            :disabled="cleaningGhosts"
            @click="handleCleanupGhosts"
          >
            <Trash2 class="w-3.5 h-3.5" />
            <span>{{ cleaningGhosts ? '清理中...' : '清理残留' }}</span>
          </button>
        </div>
      </div>

      <!-- Search, Status Filter & Quota Countdown Bar -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-3 pt-2.5 border-t border-slate-200/70 dark:border-slate-800/80">
        <!-- Search Input & Status Pills -->
        <div class="flex items-center gap-2 flex-wrap flex-1 min-w-0">
          <div class="relative w-full sm:w-64">
            <Search class="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              v-model="searchKeyword"
              type="text"
              placeholder="搜索账号名、邮箱、u/0..."
              class="w-full pl-8 pr-3 py-1.5 bg-white dark:bg-slate-950/90 border border-slate-200 dark:border-cyan-400/25 rounded-xl text-xs outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20 font-mono transition-all"
            >
          </div>

          <!-- Status Filter Pills -->
          <div class="flex items-center bg-slate-100 dark:bg-slate-950/85 border border-slate-200/70 dark:border-slate-800 p-0.5 rounded-xl text-xs font-semibold">
            <button
              type="button"
              class="px-3 py-1 rounded-lg transition-all cursor-pointer"
              :class="statusFilter === 'all'
                ? 'bg-white text-indigo-700 dark:bg-cyan-500/20 dark:text-cyan-200 dark:border dark:border-cyan-400/35 shadow-2xs'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'"
              @click="statusFilter = 'all'"
            >
              全部
            </button>
            <button
              type="button"
              class="px-3 py-1 rounded-lg transition-all cursor-pointer"
              :class="statusFilter === 'ready'
                ? 'bg-white text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300 dark:border dark:border-emerald-400/35 shadow-2xs'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'"
              @click="statusFilter = 'ready'"
            >
              就绪
            </button>
            <button
              type="button"
              class="px-3 py-1 rounded-lg transition-all cursor-pointer"
              :class="statusFilter === 'limited'
                ? 'bg-white text-amber-700 dark:bg-amber-500/20 dark:text-amber-300 dark:border dark:border-amber-400/35 shadow-2xs'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'"
              @click="statusFilter = 'limited'"
            >
              冷却/耗尽
            </button>
            <button
              type="button"
              class="px-3 py-1 rounded-lg transition-all cursor-pointer"
              :class="statusFilter === 'expired'
                ? 'bg-white text-rose-700 dark:bg-rose-500/20 dark:text-rose-300 dark:border dark:border-rose-400/35 shadow-2xs'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'"
              @click="statusFilter = 'expired'"
            >
              登录态失效
            </button>
          </div>
        </div>

        <!-- Quota Reset Functional Info -->
        <div class="flex items-center gap-1.5 text-xs text-indigo-600 dark:text-cyan-300/90 font-mono shrink-0">
          <Clock class="w-3.5 h-3.5" />
          <span>每日额度刷新 ({{ quotaResetLabel }}): 还剩 <b>{{ hoursUntilPacificMidnight }}</b></span>
        </div>
      </div>
    </div>

    <!-- Tree Body -->
    <div class="divide-y divide-slate-200/60 dark:divide-cyan-400/15">
      <CookieGroupBlock
        v-for="group in cookieGroups"
        :key="group.id"
        :group="group"
        :collapsed="isGroupCollapsed(group.id)"
        @toggle="toggleCookieGroup(group.id)"
        @delete-group="handleDeleteCookieGroup(group)"
      >
        <AccountRow
          v-for="acc in group.accounts"
          :key="acc.id"
          :account="acc"
          :active="acc.id === activeId"
          :activating="accountsStore.activatingId === acc.id"
          :force-expanded="forceExpandAllModels"
          @activate="accountsStore.activateAccount(acc.id)"
          @delete="handleDeleteAccount(acc)"
          @edit-name="emit('editName', acc)"
          @clear-cooldown="acc.session_expired ? handleReverifyAccount(acc) : handleClearAccountCooldown(acc.id)"
          @clear-model="handleClearModelCooldown(acc.id, $event)"
        />
      </CookieGroupBlock>

      <!-- Empty State -->
      <div
        v-if="!filteredAccounts.length"
        class="py-16 text-center text-slate-400 space-y-3"
      >
        <Cookie class="w-10 h-10 text-slate-300 dark:text-slate-700 mx-auto" />
        <div class="text-sm font-medium text-slate-600 dark:text-slate-300">
          {{ searchKeyword || statusFilter !== 'all' ? '未找到匹配的账号' : '未导入账号' }}
        </div>
        <p class="text-xs text-slate-400 max-w-sm mx-auto">
          {{ searchKeyword || statusFilter !== 'all' ? '请尝试更换搜索词或筛选条件。' : '点击上方导入按钮添加凭据。' }}
        </p>
      </div>
    </div>
  </div>
</template>
