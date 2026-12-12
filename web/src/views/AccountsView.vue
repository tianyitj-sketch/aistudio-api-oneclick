<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { poolApi } from '@/api/pool.ts'
import { useAccountsStore } from '@/stores/accounts.ts'
import { useSystemStore } from '@/stores/system.ts'
import { useToastStore } from '@/stores/toast.ts'
import { usePolling } from '@/composables/usePolling.ts'
import type { AccountWithStats } from '@/types/accounts.ts'
import type { PreferFreeMode } from '@/types/pool.ts'
import Button from '@/components/ui/Button.vue'
import AccountTable from '@/components/accounts/AccountTable.vue'
import CookieImportModal from '@/components/modals/CookieImportModal.vue'
import EditAccountModal from '@/components/modals/EditAccountModal.vue'
import {
  Plus,
  RotateCcw,
  ArrowRightLeft,
  BookmarkPlus,
  SlidersHorizontal,
  Trash2,
  Folder,
  Check,
  Sparkles,
  BookmarkCheck,
} from 'lucide-vue-next'
const accountsStore = useAccountsStore()
const systemStore = useSystemStore()
const toast = useToastStore()

const importModalOpen = ref(false)
const importingAll = ref(false)
const editModalOpen = ref(false)
const editingAccount = ref<AccountWithStats | null>(null)
const snapshotModalOpen = ref(false)
const snapshotName = ref('')
const snapshotDesc = ref('')
const selectedGroup = ref<string>('ALL')

const preferFreeMode = ref<PreferFreeMode>('hydrogen_flash')
const rememberPaidAccount = ref<boolean>(true)
const savingPreferFree = ref<boolean>(false)

const enabledFreeCount = computed(() =>
  accountsStore.accounts.filter((a) => a.enabled !== false && (a.tier || 'Free').toLowerCase() === 'free').length,
)
const enabledPaidCount = computed(() =>
  accountsStore.accounts.filter((a) => {
    const t = (a.tier || 'Free').toLowerCase()
    return a.enabled !== false && (t === 'pro' || t === 'ultra' || t === 'ultra_20x')
  }).length,
)

async function loadPreferFreePolicy() {
  try {
    const res = await poolApi.preferFreePolicy()
    preferFreeMode.value = res.prefer_free_mode || 'hydrogen_flash'
    rememberPaidAccount.value = res.remember_paid_account !== false
  } catch {
    // ignore
  }
}

async function handleSetPreferFreeMode(mode: PreferFreeMode) {
  if (savingPreferFree.value || preferFreeMode.value === mode) return
  savingPreferFree.value = true
  try {
    const res = await poolApi.updatePreferFreePolicy({ prefer_free_mode: mode })
    preferFreeMode.value = res.prefer_free_mode
    const labelMap: Record<PreferFreeMode, string> = {
      off: '已关闭 Free 优先调度（恢复默认黏着）',
      hydrogen_flash: '已开启：4h + 3.8 Flash 优先耗尽 Free 号',
      all_free: '已开启：全部非付费模型优先耗尽 Free 号',
    }
    toast.success(labelMap[mode])
  } catch (err) {
    toast.error(err instanceof Error ? err.message : '更新 Free 优先策略失败')
  } finally {
    savingPreferFree.value = false
  }
}

async function handleToggleRememberPaid() {
  if (savingPreferFree.value) return
  const nextVal = !rememberPaidAccount.value
  savingPreferFree.value = true
  try {
    const res = await poolApi.updatePreferFreePolicy({ remember_paid_account: nextVal })
    rememberPaidAccount.value = res.remember_paid_account
    toast.success(nextVal ? '已开启：4a/4n 等付费模型自动切回上次付费号' : '已关闭付费号黏着记忆')
  } catch (err) {
    toast.error(err instanceof Error ? err.message : '更新付费号记忆开关失败')
  } finally {
    savingPreferFree.value = false
  }
}

async function loadData() {
  await Promise.all([
    accountsStore.fetchAll(),
    accountsStore.fetchPresets(),
    accountsStore.fetchGroups(),
  ])
}

onMounted(() => {
  void loadData()
  void loadPreferFreePolicy()
})
usePolling(loadData, 8000)

const allGroups = computed(() => {
  const set = new Set<string>()
  accountsStore.accounts.forEach((a) => {
    if (a.group) set.add(a.group)
  })
  accountsStore.groups.forEach((g) => {
    if (g) set.add(g)
  })
  return Array.from(set).sort()
})

const filteredAccounts = computed(() => {
  if (selectedGroup.value === 'ALL') {
    return accountsStore.accountRows
  }
  return accountsStore.accountRows.filter((a) => (a.group || 'default') === selectedGroup.value)
})

function handleEditName(acc: AccountWithStats) {
  editingAccount.value = acc
  editModalOpen.value = true
}

async function handleClearAllCooldowns() {
  if (confirm('确定要清除全部账号的所有模型 429 锁定吗？')) {
    await systemStore.clearCooldown()
    await accountsStore.fetchAll()
  }
}

async function handleForceNext() {
  await systemStore.forceNextAccount()
  await accountsStore.fetchAll()
}

async function handleApplyPreset(presetId: string) {
  await accountsStore.applyPreset(presetId)
}

async function handleSaveSnapshot() {
  if (!snapshotName.value.trim()) return
  await accountsStore.createSnapshotPreset(snapshotName.value.trim(), snapshotDesc.value.trim())
  snapshotName.value = ''
  snapshotDesc.value = ''
  snapshotModalOpen.value = false
}

async function handleDeletePreset(presetId: string, name: string) {
  if (confirm(`确定删除自定义方案「${name}」吗？`)) {
    await accountsStore.deletePreset(presetId)
  }
}

async function handleImportAllFromBrowser() {
  importingAll.value = true
  try {
    const res = await poolApi.triggerExtensionSync({
      mode: 'import_all',
      reason: 'accounts_view_import_all',
    })
    if (res.ok) {
      toast.success(res.message || `一键导入完成：新增 ${res.imported_count ?? 0}，更新 ${res.updated_count ?? 0}`)
      await loadData()
    } else {
      toast.error(res.error || '一键导入失败，请确认扩展已连接且浏览器已登录 Google PG')
    }
  } catch (err) {
    toast.error(err instanceof Error ? err.message : '一键导入失败')
  } finally {
    importingAll.value = false
  }
}
</script>

<template>
  <div class="space-y-5">
    <!-- Top Action Bar -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div class="flex items-center gap-3">
        <h2 class="text-xl sm:text-2xl font-black tracking-tight grad-title">
          账号与号池管理
        </h2>
      </div>

      <div class="flex items-center gap-2 flex-wrap">
        <Button
          variant="outline"
          size="md"
          :loading="systemStore.resettingCooldown"
          title="清除所有账号的 429 冷却与配额耗尽标记"
          @click="handleClearAllCooldowns"
        >
          <RotateCcw class="w-4 h-4" />
          <span>重置锁定</span>
        </Button>

        <Button
          variant="outline"
          size="md"
          :loading="systemStore.switchingNext"
          title="手动顺延切换至下一个可用账号"
          @click="handleForceNext"
        >
          <ArrowRightLeft class="w-4 h-4" />
          <span>切换下一账号</span>
        </Button>

        <Button
          variant="outline"
          size="md"
          :loading="importingAll"
          title="不受「仅更新号池已有账号」限制，从浏览器扩展一键导入该网站已有的全部 Google 账号 Cookie"
          @click="handleImportAllFromBrowser"
        >
          <Plus class="w-4 h-4" />
          <span>一键导入所有 Cookie</span>
        </Button>

        <Button
          variant="primary"
          size="md"
          @click="importModalOpen = true"
        >
          <Plus class="w-4 h-4" />
          <span>导入 Cookies</span>
        </Button>
      </div>
    </div>

    <!-- Free-First Priority Scheduling Ribbon -->
    <div class="bg-white dark:bg-[#0d1527]/90 border border-slate-200/80 dark:border-cyan-400/20 rounded-2xl p-3.5 sm:p-4 shadow-2xs space-y-2.5">
      <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div class="flex items-start sm:items-center gap-2.5 min-w-0">
          <div class="w-8 h-8 rounded-xl shrink-0 flex items-center justify-center bg-gradient-to-br from-sky-500 to-indigo-600 dark:from-cyan-500 dark:to-indigo-600 text-white shadow-xs">
            <Sparkles class="w-4 h-4" />
          </div>
          <div class="min-w-0">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="text-xs sm:text-sm font-bold text-slate-900 dark:text-white">
                Free 优先省付费号调度
              </span>
              <span
                class="px-2 py-0.5 rounded-full text-[10px] font-semibold border"
                :class="preferFreeMode === 'off'
                  ? 'bg-slate-100 text-slate-500 border-slate-200 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700'
                  : 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/18 dark:text-emerald-300 dark:border-emerald-400/40'"
              >
                {{
                  preferFreeMode === 'off'
                    ? '已关闭'
                    : preferFreeMode === 'hydrogen_flash'
                      ? '4h + 3.8 Flash 生效中'
                      : '全部 Free 模型生效中'
                }}
              </span>
              <span class="text-[11px] font-mono text-slate-500 dark:text-cyan-200/80">
                当前可用池：Free {{ enabledFreeCount }} 个 · 付费 {{ enabledPaidCount }} 个
              </span>
            </div>
            <p class="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 leading-relaxed">
              <template v-if="preferFreeMode === 'hydrogen_flash'">
                收到 4h（hydrogen）与 3.8 Flash 请求时，无论当前激活哪个号，都会先切到 Free 号用到全部 429 冷却，再无缝切 Plus / Pro / Ultra 兜底。
              </template>
              <template v-else-if="preferFreeMode === 'all_free'">
                所有 Free 可调用的非付费模型都将优先耗尽全部 Free 号，全部冷却后自动切付费号兜底；4a / 4n 等付费专属模型仍直走 Pro / Ultra。
              </template>
              <template v-else>
                当前按默认黏着/权重调度（若激活着付费号，4h / 3.8 Flash 会继续消耗该付费号直到触发 429）。
              </template>
            </p>
          </div>
        </div>

        <div class="flex items-center gap-2.5 flex-wrap shrink-0">
          <!-- 3-Mode Segmented Control -->
          <div class="inline-flex items-center bg-slate-100 dark:bg-slate-950/90 border border-slate-200/80 dark:border-slate-800 p-0.5 rounded-xl text-xs font-semibold">
            <button
              type="button"
              :disabled="savingPreferFree"
              class="px-2.5 py-1 rounded-lg transition-all cursor-pointer disabled:opacity-50"
              :class="preferFreeMode === 'off'
                ? 'bg-white text-slate-800 dark:bg-slate-800 dark:text-white shadow-2xs'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'"
              @click="handleSetPreferFreeMode('off')"
            >
              关闭
            </button>
            <button
              type="button"
              :disabled="savingPreferFree"
              class="px-2.5 py-1 rounded-lg transition-all cursor-pointer disabled:opacity-50"
              :class="preferFreeMode === 'hydrogen_flash'
                ? 'bg-white text-indigo-700 dark:bg-cyan-500/22 dark:text-cyan-200 dark:border dark:border-cyan-400/35 shadow-2xs'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'"
              @click="handleSetPreferFreeMode('hydrogen_flash')"
            >
              4h + 3.8 Flash
            </button>
            <button
              type="button"
              :disabled="savingPreferFree"
              class="px-2.5 py-1 rounded-lg transition-all cursor-pointer disabled:opacity-50"
              :class="preferFreeMode === 'all_free'
                ? 'bg-white text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300 dark:border dark:border-emerald-400/35 shadow-2xs'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'"
              @click="handleSetPreferFreeMode('all_free')"
            >
              全部 Free 模型
            </button>
          </div>

          <!-- Remember Paid Account Toggle -->
          <button
            type="button"
            :disabled="savingPreferFree"
            class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-[11px] font-semibold border transition-all cursor-pointer disabled:opacity-50"
            :class="rememberPaidAccount
              ? 'bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-500/16 dark:text-amber-200 dark:border-amber-400/35'
              : 'bg-slate-50 text-slate-500 border-slate-200 dark:bg-slate-900 dark:text-slate-400 dark:border-slate-700'"
            title="开启后，4h/3.8 Flash 临时切去 Free 号后，下次来 4a/4n 等付费请求会自动优先回到之前正在用的付费号"
            @click="handleToggleRememberPaid"
          >
            <BookmarkCheck class="w-3.5 h-3.5" />
            <span>4a/4n 记住付费号：{{ rememberPaidAccount ? '开' : '关' }}</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Presets & Custom Schemes Ribbon -->
    <div class="bg-white border border-slate-200/80 rounded-2xl p-3.5 shadow-2xs space-y-2.5">
      <div class="flex items-center justify-between text-xs">
        <div class="flex items-center gap-1.5 font-medium text-gray-700">
          <SlidersHorizontal class="w-3.5 h-3.5 text-brand-600" />
          <span>账号预设</span>
        </div>
        <button
          type="button"
          class="inline-flex items-center gap-1 text-[11px] font-medium text-brand-600 hover:text-brand-700 bg-brand-50 hover:bg-brand-100/80 px-2 py-1 rounded-md transition-colors cursor-pointer"
          @click="snapshotModalOpen = true"
        >
          <BookmarkPlus class="w-3 h-3" />
          <span>保存当前方案</span>
        </button>
      </div>

      <div class="flex items-center gap-1.5 flex-wrap">
        <div
          v-for="p in accountsStore.presets"
          :key="p.id"
          class="inline-flex items-center rounded-lg border text-xs font-medium transition-all"
          :class="[
            accountsStore.applyingPresetId === p.id
              ? 'bg-brand-100 border-brand-300 text-brand-800'
              : 'bg-gray-50 border-gray-200 text-gray-700 hover:bg-gray-100',
          ]"
        >
          <button
            type="button"
            class="px-2.5 py-1 cursor-pointer flex items-center gap-1"
            :title="p.description || p.name"
            :disabled="accountsStore.applyingPresetId !== null"
            @click="handleApplyPreset(p.id)"
          >
            <span>{{ p.name }}</span>
          </button>
          <button
            v-if="!p.is_system"
            type="button"
            class="pr-1.5 pl-0.5 py-1 text-gray-400 hover:text-rose-600 transition-colors cursor-pointer"
            title="删除此方案"
            @click.stop="handleDeletePreset(p.id, p.name)"
          >
            <Trash2 class="w-3 h-3" />
          </button>
        </div>
      </div>
    </div>

    <!-- Group Tabs Filter Bar -->
    <div class="flex items-center justify-between border-b border-gray-200 pb-2 gap-2 flex-wrap">
      <div class="flex items-center gap-1.5 flex-wrap">
        <button
          type="button"
          class="px-3 py-1 rounded-lg text-xs font-medium transition-colors cursor-pointer"
          :class="[
            selectedGroup === 'ALL'
              ? 'bg-brand-600 text-white shadow-2xs'
              : 'text-gray-600 hover:bg-gray-100',
          ]"
          @click="selectedGroup = 'ALL'"
        >
          全部分组 ({{ accountsStore.accounts.length }})
        </button>

        <button
          v-for="grp in allGroups"
          :key="grp"
          type="button"
          class="px-3 py-1 rounded-lg text-xs font-medium transition-colors cursor-pointer flex items-center gap-1"
          :class="[
            selectedGroup === grp
              ? 'bg-brand-600 text-white shadow-2xs'
              : 'text-gray-600 hover:bg-gray-100 bg-white border border-gray-200/80',
          ]"
          @click="selectedGroup = grp"
        >
          <Folder class="w-3 h-3 opacity-70" />
          <span>{{ grp }}</span>
        </button>
      </div>
    </div>

    <!-- Account Table -->
    <AccountTable
      :accounts="filteredAccounts"
      :active-id="accountsStore.activeId"
      @edit-name="handleEditName"
    />

    <!-- Snapshot Save Modal -->
    <div
      v-if="snapshotModalOpen"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-xs"
    >
      <div class="bg-white rounded-2xl p-5 w-full max-w-md shadow-xl border border-gray-100 space-y-4">
        <h3 class="font-bold text-gray-900 text-base">
          保存账号预设
        </h3>
        <div class="p-2.5 bg-brand-50/70 border border-brand-200/60 rounded-xl text-xs text-brand-900">
          当前方案将包含 <strong>{{ accountsStore.accounts.filter(a => a.enabled !== false).length }}</strong> 个已启用账号
        </div>
        <div class="space-y-3 text-xs">
          <div>
            <label class="block font-medium text-gray-700 mb-1">方案名称</label>
            <input
              v-model="snapshotName"
              type="text"
              placeholder="如：白班专属池、低延迟优先等"
              class="w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500 font-sans"
            >
          </div>
          <div>
            <label class="block font-medium text-gray-700 mb-1">方案备注（可选）</label>
            <input
              v-model="snapshotDesc"
              type="text"
              placeholder="说明此方案的适用场景"
              class="w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500 font-sans"
            >
          </div>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button
            variant="outline"
            size="sm"
            @click="snapshotModalOpen = false"
          >
            取消
          </Button>
          <Button
            variant="primary"
            size="sm"
            :disabled="!snapshotName.trim()"
            @click="handleSaveSnapshot"
          >
            <Check class="w-3.5 h-3.5" />
            <span>确认保存</span>
          </Button>
        </div>
      </div>
    </div>

    <!-- Cookie Import Modal -->
    <CookieImportModal v-model="importModalOpen" />

    <!-- Edit Account Name Modal -->
    <EditAccountModal
      v-model="editModalOpen"
      :account="editingAccount"
    />
  </div>
</template>
