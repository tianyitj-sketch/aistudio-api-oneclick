<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import type { AccountWithStats } from '@/types/accounts.ts'
import Button from '@/components/ui/Button.vue'
import ModelQuotaGrid from './ModelQuotaGrid.vue'
import {
  CheckCircle2,
  Clock,
  Trash2,
  Edit2,
  Layers,
  RotateCcw,
  AlertCircle,
  RefreshCw,
  Mail,
  Tag,
  Check,
} from 'lucide-vue-next'
import { useAccountsStore } from '@/stores/accounts.ts'

const props = defineProps<{
  account: AccountWithStats
  active: boolean
  activating?: boolean
  forceExpanded?: boolean
}>()

const emit = defineEmits<{
  activate: []
  delete: []
  editName: []
  clearCooldown: []
  clearModel: [model: string]
}>()

const ACCOUNT_EXPANDED_KEY = 'aistudio_accounts_expanded_quotas'
function readExpandedPref(id: string): boolean {
  try {
    const raw = localStorage.getItem(ACCOUNT_EXPANDED_KEY)
    if (!raw) return false
    const arr = JSON.parse(raw)
    return Array.isArray(arr) && arr.includes(id)
  } catch {
    return false
  }
}
function writeExpandedPref(id: string, val: boolean) {
  try {
    const raw = localStorage.getItem(ACCOUNT_EXPANDED_KEY)
    const set = new Set<string>(raw ? JSON.parse(raw) : [])
    if (val) set.add(id)
    else set.delete(id)
    localStorage.setItem(ACCOUNT_EXPANDED_KEY, JSON.stringify(Array.from(set)))
  } catch {
    // ignore
  }
}

const modelsExpanded = ref(readExpandedPref(props.account.id))

watch(
  () => props.forceExpanded,
  (val) => {
    if (val === true) {
      modelsExpanded.value = true
    } else if (val === false) {
      modelsExpanded.value = readExpandedPref(props.account.id)
    }
  },
)

function toggleModelsExpanded() {
  modelsExpanded.value = !modelsExpanded.value
  writeExpandedPref(props.account.id, modelsExpanded.value)
}

const todayRequests = computed(() => {
  const reqs = props.account.model_requests || {}
  return Object.values(reqs).reduce((sum, count) => sum + (Number(count) || 0), 0)
})

const todayRateLimited = computed(() => {
  const rates = props.account.model_rate_limited || {}
  return Object.values(rates).reduce((sum, count) => sum + (Number(count) || 0), 0)
})

const activeCooldownSeconds = computed(() => {
  let maxSec = Number(props.account.cooldown_remaining || 0)
  const mCds = props.account.model_cooldowns || {}
  for (const val of Object.values(mCds)) {
    const n = Number(val || 0)
    if (n > maxSec) maxSec = n
  }
  const todayModels = props.account.today_models || {}
  for (const detail of Object.values(todayModels)) {
    const n = Number(detail?.cooldown_remaining || 0)
    if (n > maxSec) maxSec = n
  }
  return maxSec
})

const activeCooldownText = computed(() => {
  const secs = activeCooldownSeconds.value
  if (secs <= 0) return ''
  if (secs < 60) return `剩 ${Math.ceil(secs)} 秒`
  const mins = Math.ceil(secs / 60)
  if (mins < 60) return `剩 ${mins} 分`
  const h = Math.floor(mins / 60)
  const m = mins % 60
  return m > 0 ? `剩 ${h}时${m}分` : `剩 ${h} 小时`
})

const isCoolingNow = computed(() => activeCooldownSeconds.value > 0)
const showClearLockBtn = computed(
  () =>
    !props.account.session_expired &&
    (isCoolingNow.value || todayRateLimited.value > 0 || props.account.is_available === false),
)

const accountsStore = useAccountsStore()
const detectingEmail = ref(false)
const detectingTier = ref(false)
const togglingEnabled = ref(false)
const editingGroup = ref(false)
const groupInput = ref('')

const accountTier = computed(() => {
  return props.account.tier || 'Free'
})

const isEnabled = computed(() => {
  return props.account.enabled !== false
})

async function handleToggleEnabled() {
  togglingEnabled.value = true
  try {
    await accountsStore.toggleAccountEnabled(props.account.id)
  } finally {
    togglingEnabled.value = false
  }
}

function startEditGroup() {
  groupInput.value = props.account.group || 'default'
  editingGroup.value = true
}

async function saveGroup() {
  if (!editingGroup.value) return
  const target = groupInput.value.trim() || 'default'
  editingGroup.value = false
  if (target !== (props.account.group || 'default')) {
    await accountsStore.updateAccountGroup(props.account.id, target)
  }
}

async function handleDetectEmail() {
  detectingEmail.value = true
  try {
    await accountsStore.detectAccountEmail(props.account.id)
  } finally {
    detectingEmail.value = false
  }
}

async function handleDetectTier() {
  detectingTier.value = true
  try {
    await accountsStore.detectAccountTier(props.account.id)
  } finally {
    detectingTier.value = false
  }
}
</script>

<template>
  <div
    class="relative overflow-hidden border rounded-2xl p-3.5 transition-all"
    :class="[
      !isEnabled
        ? 'border-slate-200 dark:border-slate-800 bg-slate-100/70 dark:bg-slate-900/50 opacity-60'
        : account.session_expired
          ? 'border-rose-300 dark:border-rose-400/45 bg-rose-50/40 dark:bg-[#1a0f1a]/90'
          : active
            ? 'border-indigo-300/80 dark:border-cyan-400/45 bg-gradient-to-r from-sky-50/90 via-white/95 to-white/95 dark:from-cyan-950/60 dark:via-[#0d1629]/95 dark:to-[#0b1222]/95 shadow-sm dark:shadow-md dark:shadow-cyan-950/50'
            : isCoolingNow
              ? 'border-amber-300/80 dark:border-amber-400/40 bg-amber-50/35 dark:bg-[#151828]/92'
              : 'border-slate-200/80 dark:border-slate-800/90 bg-white/90 dark:bg-[#0c1324]/88 hover:border-indigo-200 dark:hover:border-cyan-400/30',
    ]"
  >
    <!-- 激活账号左侧渐变指示条 -->
    <div
      v-if="active && isEnabled && !account.session_expired"
      class="pointer-events-none absolute left-0 top-2.5 bottom-2.5 w-1 rounded-r-full bg-gradient-to-b from-sky-500 to-indigo-600 dark:from-cyan-400 dark:to-indigo-500"
    />

    <!-- Sub-Account Header Bar -->
    <div
      class="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5"
      :class="active && isEnabled && !account.session_expired ? 'pl-2' : ''"
    >
      <div class="flex items-center gap-2.5 min-w-0">
        <!-- Enable/Disable Switch -->
        <button
          type="button"
          role="switch"
          :aria-checked="isEnabled"
          :disabled="togglingEnabled"
          class="relative inline-flex h-5 w-9 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none"
          :class="[isEnabled ? 'bg-emerald-500' : 'bg-slate-300 dark:bg-slate-700', { 'opacity-50 cursor-wait': togglingEnabled }]"
          title="启用或禁用此账号参与调度"
          @click="handleToggleEnabled"
        >
          <span
            class="pointer-events-none inline-block h-4 w-4 transform rounded-full bg-white shadow-sm ring-0 transition duration-200 ease-in-out"
            :class="isEnabled ? 'translate-x-4' : 'translate-x-0'"
          />
        </button>

        <!-- User Index Badge: u/0, u/1... -->
        <span
          class="px-2.5 py-0.5 rounded-full text-[11px] font-mono font-bold shrink-0 border"
          :class="[
            !isEnabled
              ? 'bg-slate-100 text-slate-500 border-slate-200 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700'
              : account.session_expired
                ? 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/20 dark:text-rose-300 dark:border-rose-400/40'
                : active
                  ? 'bg-gradient-to-r from-sky-500 to-indigo-600 dark:from-cyan-400 dark:to-indigo-500 text-white dark:text-slate-950 border-transparent shadow-xs'
                  : 'bg-sky-50 text-sky-700 border-sky-200 dark:bg-cyan-500/12 dark:text-cyan-300 dark:border-cyan-400/30',
          ]"
        >
          u/{{ account.auth_user }}
        </span>

        <!-- Benefit Tier Badge: Free / Plus / Pro / Ultra -->
        <button
          type="button"
          class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold shrink-0 border transition-opacity hover:opacity-85 cursor-pointer"
          :class="[
            accountTier.startsWith('Ultra')
              ? 'bg-purple-50 text-purple-700 border-purple-200 dark:bg-purple-500/18 dark:text-purple-300 dark:border-purple-400/35'
              : accountTier === 'Pro'
                ? 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-400/35'
                : accountTier === 'Plus'
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-400/35'
                  : 'bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800/90 dark:text-slate-300 dark:border-slate-700',
            { 'opacity-50 cursor-wait': detectingTier },
          ]"
          :disabled="detectingTier"
          title="点击重新探测此子账号的订阅类型 (Free / Plus / Pro / Ultra)"
          @click="handleDetectTier"
        >
          {{ detectingTier ? '...' : accountTier }}
        </button>

        <!-- Group Tag / Inline Editor -->
        <div class="flex items-center">
          <div
            v-if="editingGroup"
            class="flex items-center gap-1"
          >
            <input
              v-model="groupInput"
              type="text"
              class="px-1.5 py-0.5 text-[11px] font-mono border rounded focus:outline-none focus:ring-1 focus:ring-brand-500 w-20"
              placeholder="group"
              @keydown.enter="saveGroup"
              @blur="saveGroup"
            >
            <button
              type="button"
              class="text-emerald-500 hover:text-emerald-400 cursor-pointer"
              @click="saveGroup"
            >
              <Check class="w-3 h-3" />
            </button>
          </div>
          <button
            v-else
            type="button"
            class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-mono font-medium text-slate-600 dark:text-slate-300 bg-slate-100 dark:bg-slate-800/80 hover:bg-slate-200/80 dark:hover:bg-slate-700 transition-colors cursor-pointer border border-slate-200 dark:border-slate-700"
            title="点击修改所属分组"
            @click="startEditGroup"
          >
            <Tag class="w-2.5 h-2.5 text-slate-400" />
            <span>{{ account.group || 'default' }}</span>
          </button>
        </div>

        <!-- Account Name & Memo -->
        <div class="truncate">
          <div class="flex items-center gap-1.5">
            <span class="font-bold text-slate-900 dark:text-white text-xs truncate">
              {{ account.email || account.name || 'Google Account' }}
            </span>
            <button
              type="button"
              class="text-slate-400 hover:text-slate-700 dark:hover:text-cyan-300 transition-colors cursor-pointer"
              title="重命名账号"
              @click="emit('editName')"
            >
              <Edit2 class="w-3 h-3" />
            </button>
          </div>
          <div class="text-[11px] text-slate-500 dark:text-slate-400 font-mono truncate flex items-center gap-1.5">
            <span
              v-if="account.email && account.name && account.name !== account.email"
              class="text-slate-500 dark:text-slate-400"
            >{{ account.name }} ·</span>
            <span
              v-else-if="!account.email"
              class="text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-500/15 px-1 rounded text-[10px] border border-amber-200 dark:border-amber-400/30"
            >未记录邮箱</span>
            <span>ID: {{ account.id }}</span>
          </div>
        </div>
      </div>

      <!-- Sub-Account Stats & Controls -->
      <div class="flex items-center gap-2 sm:gap-2.5 shrink-0 flex-wrap">
        <div class="flex items-center gap-2 text-xs font-mono">
          <span class="text-slate-700 dark:text-cyan-100">
            今日: <strong class="text-slate-900 dark:text-white">{{ todayRequests }}</strong>
          </span>
          <span class="text-slate-500 dark:text-slate-400">
            · 累计: <strong class="text-slate-700 dark:text-slate-200">{{ account.requests || 0 }}</strong>
          </span>
          <span
            class="px-2 py-0.5 rounded-full text-[11px] font-semibold border bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-400/35"
            title="历史累计成功调用次数"
          >
            成功 {{ account.success || 0 }}
          </span>
          <span
            class="px-2 py-0.5 rounded-full text-[11px] font-semibold border"
            :class="(todayRateLimited > 0 || isCoolingNow)
              ? 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/18 dark:text-rose-300 dark:border-rose-400/40'
              : 'bg-slate-100 text-slate-500 border-slate-200 dark:bg-slate-800/80 dark:text-slate-400 dark:border-slate-700'"
            :title="`今日 429 次数：${todayRateLimited}（16:00 自动归零，点「重置锁定」也会归零）\n历史累计 429：${account.rate_limited || 0} 次`"
          >
            今日429: {{ todayRateLimited }}
          </span>
        </div>

        <!-- Status Pill -->
        <div
          v-if="!isEnabled"
          class="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500 dark:text-slate-400 bg-slate-100 dark:bg-slate-800 px-2.5 py-0.5 rounded-full border border-slate-200 dark:border-slate-700"
        >
          <span>已停用</span>
        </div>
        <div
          v-else-if="account.session_expired"
          class="inline-flex items-center gap-1.5 text-[11px] font-semibold text-rose-700 dark:text-rose-300 bg-rose-50 dark:bg-rose-500/18 px-2.5 py-0.5 rounded-full border border-rose-200 dark:border-rose-400/40"
          title="该账号登录态已失效，已被系统禁用。更新 Cookie 凭据后可点击恢复。"
        >
          <AlertCircle class="w-3 h-3" />
          <span>登录态失效</span>
        </div>
        <div
          v-else-if="isCoolingNow"
          class="inline-flex items-center gap-1 text-[11px] font-bold text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-500/18 px-2.5 py-0.5 rounded-full border border-amber-300 dark:border-amber-400/40"
          title="当前存在处于 429 冷却中的模型，冷却结束或点右侧解除锁定即可恢复"
        >
          <Clock class="w-3 h-3" />
          <span>429 冷却中 ({{ activeCooldownText }})</span>
        </div>
        <div
          v-else-if="active"
          class="inline-flex items-center gap-1 text-[11px] font-bold text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-500/18 px-2.5 py-0.5 rounded-full border border-emerald-200 dark:border-emerald-400/45"
        >
          <CheckCircle2 class="w-3 h-3" />
          <span>当前激活</span>
        </div>
        <div
          v-else-if="account.is_available === false"
          class="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-500/18 px-2.5 py-0.5 rounded-full border border-amber-200 dark:border-amber-400/40"
        >
          <Clock class="w-3 h-3" />
          <span>配额耗尽</span>
        </div>
        <div
          v-else
          class="inline-flex items-center text-[11px] font-semibold text-emerald-700 dark:text-emerald-300 bg-emerald-50/70 dark:bg-slate-800/90 px-2.5 py-0.5 rounded-full border border-emerald-200/80 dark:border-slate-700"
        >
          就绪
        </div>

        <!-- Action Buttons -->
        <div class="flex items-center gap-1 ml-0.5">
          <!-- 恢复按钮 -->
          <button
            v-if="account.session_expired"
            type="button"
            class="px-2.5 py-1 text-[11px] font-semibold text-rose-700 dark:text-rose-200 bg-rose-100 dark:bg-rose-500/20 hover:bg-rose-200 dark:hover:bg-rose-500/30 border border-rose-200 dark:border-rose-400/40 rounded-lg transition-colors cursor-pointer flex items-center gap-1"
            title="解除登录态失效禁用状态并重新测试"
            @click="emit('clearCooldown')"
          >
            <RefreshCw class="w-3 h-3" />
            <span>恢复</span>
          </button>

          <Button
            v-if="!active && !account.session_expired && isEnabled"
            variant="secondary"
            size="sm"
            :loading="activating"
            @click="emit('activate')"
          >
            <span>激活</span>
          </Button>

          <button
            type="button"
            class="p-1.5 text-slate-500 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-cyan-300 hover:bg-slate-100 dark:hover:bg-slate-800/90 rounded-lg transition-colors cursor-pointer"
            :class="{ 'opacity-50 cursor-not-allowed': detectingEmail }"
            title="自动识别并记录此子账号真实邮箱与订阅类型"
            :disabled="detectingEmail"
            @click="handleDetectEmail"
          >
            <Mail class="w-3.5 h-3.5" />
          </button>

          <button
            v-if="showClearLockBtn"
            type="button"
            class="px-2 py-1 text-[11px] font-semibold text-amber-700 dark:text-amber-200 bg-amber-50 dark:bg-amber-500/18 hover:bg-amber-100 dark:hover:bg-amber-500/30 border border-amber-200 dark:border-amber-400/35 rounded-lg transition-colors cursor-pointer inline-flex items-center gap-1"
            title="清除该账号当前所有模型的 429 冷却锁定"
            @click="emit('clearCooldown')"
          >
            <RotateCcw class="w-3 h-3" />
            <span class="hidden md:inline">解锁</span>
          </button>

          <button
            type="button"
            class="p-1.5 rounded-lg transition-colors cursor-pointer"
            :class="modelsExpanded
              ? 'text-indigo-600 dark:text-cyan-300 bg-indigo-50 dark:bg-cyan-500/15'
              : 'text-slate-500 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-cyan-300 hover:bg-slate-100 dark:hover:bg-slate-800/90'"
            title="展开/收起模型今日余量明细（独立记忆）"
            @click="toggleModelsExpanded"
          >
            <Layers class="w-3.5 h-3.5" />
          </button>

          <button
            type="button"
            class="p-1.5 text-slate-400 dark:text-slate-400 hover:text-rose-600 dark:hover:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-500/15 rounded-lg transition-colors cursor-pointer border-l border-slate-200/70 dark:border-slate-700/80 pl-2 ml-0.5"
            title="删除此子账号"
            @click="emit('delete')"
          >
            <Trash2 class="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>

    <!-- Level 3: Per-Model Independent Quota/Rate Limits -->
    <ModelQuotaGrid
      v-if="modelsExpanded"
      :account="account"
      @clear-model="emit('clearModel', $event)"
    />
  </div>
</template>
