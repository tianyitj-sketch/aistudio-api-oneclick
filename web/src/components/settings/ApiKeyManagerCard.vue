<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { systemApi } from '@/api/system.ts'
import { poolApi } from '@/api/pool.ts'
import { useToastStore } from '@/stores/toast.ts'
import type { ApiKeyItem } from '@/types'
import type { KeyUsageSnapshotResponse } from '@/types/pool.ts'
import Button from '@/components/ui/Button.vue'
import Modal from '@/components/ui/Modal.vue'
import { useClipboard } from '@/composables/useClipboard.ts'
import {
  Key,
  Plus,
  Copy,
  Check,
  Eye,
  EyeOff,
  Trash2,
  Edit2,
  ShieldCheck,
  AlertTriangle,
  RefreshCw,
  BarChart3,
  RotateCcw,
} from 'lucide-vue-next'

const toast = useToastStore()

const apiKeys = ref<ApiKeyItem[]>([])
const usageSnapshot = ref<KeyUsageSnapshotResponse | null>(null)
const loading = ref(false)
const visibleKeys = ref<Set<string>>(new Set())
const { copy, copied } = useClipboard()

// 新建 Key 弹窗
const createModalOpen = ref(false)
const creating = ref(false)
const newKeyName = ref('')
const customKeyValue = ref('')

// 编辑 Key 备注名弹窗
const editModalOpen = ref(false)
const editingKey = ref<ApiKeyItem | null>(null)
const editKeyNameInput = ref('')

function fmtTokens(n: number | null | undefined): string {
  const val = Number(n || 0)
  if (val <= 0) return '0'
  if (val >= 1_000_000) return `${(val / 1_000_000).toFixed(2)}M`
  if (val >= 1_000) return `${(val / 1_000).toFixed(1)}K`
  return val.toLocaleString()
}

const totalRequestsAll = computed(() => usageSnapshot.value?.totals?.total?.requests ?? 0)
const totalTokensAll = computed(() => usageSnapshot.value?.totals?.total?.total_tokens ?? 0)
const todayRequestsAll = computed(() => usageSnapshot.value?.totals?.today?.requests ?? 0)
const todayTokensAll = computed(() => usageSnapshot.value?.totals?.today?.total_tokens ?? 0)

const extraUsageRows = computed(() => {
  if (!usageSnapshot.value) return []
  return usageSnapshot.value.items.filter(
    (item) => !item.configured && (item.total.requests > 0 || item.today.requests > 0),
  )
})

function sharePercent(requests: number): number {
  const denom = totalRequestsAll.value
  if (!denom || requests <= 0) return 0
  return Math.min(100, Math.round((requests / denom) * 100))
}

async function loadApiKeys() {
  loading.value = true
  try {
    const [keysRes, usageRes] = await Promise.all([
      systemApi.listApiKeys(),
      poolApi.keyUsage().catch(() => null),
    ])
    apiKeys.value = keysRes
    if (usageRes) usageSnapshot.value = usageRes
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : '获取 API Key 列表失败'
    toast.error(msg)
  } finally {
    loading.value = false
  }
}

async function handleResetUsage(key?: string, label?: string) {
  const tip = key
    ? `确定清空「${label || '该密钥'}」的用量统计吗？`
    : '确定清空全部 API Key 的今日与累计用量统计吗？（不影响密钥本身）'
  if (!confirm(tip)) return
  try {
    await poolApi.resetKeyUsage(key)
    toast.success(key ? `已清空「${label || '该密钥'}」的用量统计` : '已清空全部用量统计')
    await loadApiKeys()
  } catch (err: unknown) {
    toast.error(err instanceof Error ? err.message : '重置失败')
  }
}

onMounted(() => {
  loadApiKeys()
})

function toggleVisibility(key: string) {
  if (visibleKeys.value.has(key)) {
    visibleKeys.value.delete(key)
  } else {
    visibleKeys.value.add(key)
  }
}

function maskKey(key: string): string {
  if (key.length <= 12) return '••••••••••••'
  return `${key.slice(0, 8)}••••••••${key.slice(-4)}`
}

function handleCopy(key: string) {
  void copy(key, key, '已复制 API Key 到剪贴板')
}

function openCreateModal() {
  newKeyName.value = ''
  customKeyValue.value = ''
  createModalOpen.value = true
}

async function handleCreateKey() {
  creating.value = true
  try {
    const created = await systemApi.createApiKey({
      name: newKeyName.value.trim() || 'API Key',
      key: customKeyValue.value.trim() || undefined,
    })
    toast.success(`成功创建 API Key: ${created.name}`)
    createModalOpen.value = false
    await loadApiKeys()
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : '创建 API Key 失败'
    toast.error(msg)
  } finally {
    creating.value = false
  }
}

function openEditModal(item: ApiKeyItem) {
  editingKey.value = item
  editKeyNameInput.value = item.name
  editModalOpen.value = true
}

async function handleSaveEditName() {
  if (!editingKey.value) return
  const name = editKeyNameInput.value.trim()
  if (!name) return

  try {
    await systemApi.updateApiKeyName(editingKey.value.key, { name })
    toast.success('API Key 备注名已更新')
    editModalOpen.value = false
    await loadApiKeys()
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : '更新备注失败'
    toast.error(msg)
  }
}

async function handleDeleteKey(item: ApiKeyItem) {
  if (confirm(`确定要删除 API Key "${item.name}" 吗？删除后使用该 Key 的客户端将无法访问。`)) {
    try {
      await systemApi.deleteApiKey(item.key)
      toast.success('API Key 已删除')
      await loadApiKeys()
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : '删除失败'
      toast.error(msg)
    }
  }
}
</script>

<template>
  <div class="bg-white border border-gray-200/80 rounded-2xl p-6 shadow-xs space-y-5">
    <!-- Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-100 pb-4">
      <div class="flex items-center gap-2">
        <Key class="w-4 h-4 text-brand-600" />
        <div>
          <h3 class="font-semibold text-gray-900 text-sm">
            客户端 API 密钥 (API Keys)
          </h3>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <Button
          variant="outline"
          size="sm"
          :loading="loading"
          @click="loadApiKeys"
        >
          <RefreshCw class="w-3.5 h-3.5" />
          <span>刷新统计</span>
        </Button>
        <Button
          v-if="totalRequestsAll > 0"
          variant="ghost"
          size="sm"
          @click="handleResetUsage()"
        >
          <RotateCcw class="w-3.5 h-3.5" />
          <span>清空统计</span>
        </Button>
        <Button
          variant="primary"
          size="sm"
          @click="openCreateModal"
        >
          <Plus class="w-3.5 h-3.5" />
          <span>创建 API Key</span>
        </Button>
      </div>
    </div>

    <!-- 按 Key 汇总统计概览 -->
    <div
      v-if="usageSnapshot && (apiKeys.length || extraUsageRows.length)"
      class="rounded-xl border border-slate-200/80 bg-slate-50/70 px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs"
    >
      <div class="flex items-center gap-2 text-slate-700 font-semibold">
        <BarChart3 class="w-4 h-4 text-brand-600" />
        <span>按 API Key 用量统计（{{ usageSnapshot.today_date }}）</span>
      </div>
      <div class="flex flex-wrap items-center gap-4 font-mono text-[11px] text-slate-600">
        <span>今日总计：<b class="text-slate-900">{{ todayRequestsAll }}</b> 次 · <b class="text-brand-700">{{ fmtTokens(todayTokensAll) }}</b> tok</span>
        <span>累计总计：<b class="text-slate-900">{{ totalRequestsAll }}</b> 次 · <b class="text-brand-700">{{ fmtTokens(totalTokensAll) }}</b> tok</span>
      </div>
    </div>

    <!-- Status Banner -->
    <div
      v-if="!apiKeys.length"
      class="p-4 bg-amber-50/70 border border-amber-200/80 rounded-xl text-xs text-amber-900 flex items-start gap-3"
    >
      <AlertTriangle class="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
      <div>
        未配置 API Key 时接口开放访问。添加密钥后将对入站请求进行校验，并按不同密钥分别统计你与朋友的调用次数和 Token 消耗。
      </div>
    </div>
    <!-- Key List Table -->
    <div
      v-if="apiKeys.length || extraUsageRows.length"
      class="overflow-x-auto border border-gray-100 rounded-xl"
    >
      <table class="w-full text-left border-collapse text-xs">
        <thead>
          <tr class="bg-gray-50 text-gray-500 font-semibold border-b border-gray-100">
            <th class="py-3 px-4">
              备注名称
            </th>
            <th class="py-3 px-4">
              API 密钥 (Token)
            </th>
            <th class="py-3 px-4">
              今日用量
            </th>
            <th class="py-3 px-4">
              累计用量
            </th>
            <th class="py-3 px-4">
              最近使用
            </th>
            <th class="py-3 px-4 text-right">
              操作
            </th>
          </tr>
        </thead>
        <tbody class="divide-y divide-gray-100">
          <tr
            v-for="item in apiKeys"
            :key="item.key"
            class="hover:bg-gray-50/60 transition-colors"
          >
            <!-- Name / Memo -->
            <td class="py-3.5 px-4">
              <div class="flex items-center gap-1.5 font-semibold text-gray-900">
                <span>{{ item.name }}</span>
                <button
                  type="button"
                  class="text-gray-300 hover:text-gray-600 p-0.5 rounded cursor-pointer"
                  title="修改备注名"
                  @click="openEditModal(item)"
                >
                  <Edit2 class="w-3 h-3" />
                </button>
              </div>
              <div
                v-if="totalRequestsAll > 0"
                class="mt-1.5 flex items-center gap-1.5"
              >
                <div class="w-20 h-1.5 rounded-full bg-gray-100 overflow-hidden">
                  <div
                    class="h-full rounded-full bg-brand-500 transition-all"
                    :style="{ width: `${sharePercent(item.usage?.total?.requests ?? 0)}%` }"
                  />
                </div>
                <span class="text-[10px] font-mono text-gray-400">
                  {{ sharePercent(item.usage?.total?.requests ?? 0) }}%
                </span>
              </div>
            </td>

            <!-- Secret Key with Visibility -->
            <td class="py-3.5 px-4 font-mono">
              <div class="flex items-center gap-2">
                <span class="text-gray-800 bg-gray-50 px-2 py-0.5 rounded border border-gray-200/60">
                  {{ visibleKeys.has(item.key) ? item.key : maskKey(item.key) }}
                </span>

                <button
                  type="button"
                  class="text-gray-400 hover:text-gray-700 p-1 rounded hover:bg-gray-100 cursor-pointer"
                  :title="visibleKeys.has(item.key) ? '隐藏密钥' : '显示完整密钥'"
                  @click="toggleVisibility(item.key)"
                >
                  <EyeOff
                    v-if="visibleKeys.has(item.key)"
                    class="w-3.5 h-3.5"
                  />
                  <Eye
                    v-else
                    class="w-3.5 h-3.5"
                  />
                </button>

                <button
                  type="button"
                  class="text-gray-400 hover:text-brand-600 p-1 rounded hover:bg-brand-50 cursor-pointer"
                  title="复制密钥"
                  @click="handleCopy(item.key)"
                >
                  <Check
                    v-if="copied === item.key"
                    class="w-3.5 h-3.5 text-emerald-500"
                  />
                  <Copy
                    v-else
                    class="w-3.5 h-3.5"
                  />
                </button>
              </div>
            </td>

            <!-- Today Usage -->
            <td class="py-3.5 px-4 font-mono whitespace-nowrap">
              <div class="font-semibold text-gray-800">
                {{ item.usage?.today?.requests ?? 0 }} 次
                <span
                  v-if="(item.usage?.today?.errors ?? 0) > 0"
                  class="text-[10px] font-normal text-rose-500"
                >({{ item.usage?.today?.errors }} 错)</span>
              </div>
              <div class="text-[11px] text-gray-400">
                {{ fmtTokens(item.usage?.today?.total_tokens) }} tok
              </div>
            </td>

            <!-- Total Usage -->
            <td class="py-3.5 px-4 font-mono whitespace-nowrap">
              <div class="font-semibold text-gray-800">
                {{ item.usage?.total?.requests ?? 0 }} 次
              </div>
              <div class="text-[11px] text-gray-400">
                {{ fmtTokens(item.usage?.total?.total_tokens) }} tok
              </div>
            </td>

            <!-- Last Used -->
            <td class="py-3.5 px-4 text-gray-400 font-mono whitespace-nowrap">
              {{ item.usage?.last_used_text || item.created_at || '-' }}
            </td>

            <!-- Actions -->
            <td class="py-3.5 px-4 text-right whitespace-nowrap">
              <button
                v-if="(item.usage?.total?.requests ?? 0) > 0"
                type="button"
                class="text-gray-400 hover:text-amber-600 p-1.5 rounded-lg hover:bg-amber-50 transition-colors cursor-pointer mr-1"
                title="清空该 Key 用量统计"
                @click="handleResetUsage(item.key, item.name)"
              >
                <RotateCcw class="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                class="text-gray-400 hover:text-rose-600 p-1.5 rounded-lg hover:bg-rose-50 transition-colors cursor-pointer"
                title="删除 API Key"
                @click="handleDeleteKey(item)"
              >
                <Trash2 class="w-4 h-4" />
              </button>
            </td>
          </tr>

          <!-- 额外记录：管理密码 / 免密访问 / 已删密钥的历史用量 -->
          <tr
            v-for="extra in extraUsageRows"
            :key="extra.key_id"
            class="bg-slate-50/40 text-gray-500"
          >
            <td class="py-3 px-4 font-semibold text-gray-600">
              {{ extra.name }}
            </td>
            <td class="py-3 px-4 font-mono text-[11px] text-gray-400">
              {{ extra.key_preview }}
            </td>
            <td class="py-3 px-4 font-mono whitespace-nowrap">
              <div>{{ extra.today.requests }} 次</div>
              <div class="text-[11px] text-gray-400">{{ fmtTokens(extra.today.total_tokens) }} tok</div>
            </td>
            <td class="py-3 px-4 font-mono whitespace-nowrap">
              <div>{{ extra.total.requests }} 次</div>
              <div class="text-[11px] text-gray-400">{{ fmtTokens(extra.total.total_tokens) }} tok</div>
            </td>
            <td class="py-3 px-4 font-mono text-gray-400 whitespace-nowrap">
              {{ extra.last_used_text || '-' }}
            </td>
            <td class="py-3 px-4 text-right">
              <button
                type="button"
                class="text-gray-400 hover:text-amber-600 p-1.5 rounded-lg hover:bg-amber-50 transition-colors cursor-pointer"
                title="清空该项统计"
                @click="handleResetUsage(extra.key_id, extra.name)"
              >
                <RotateCcw class="w-3.5 h-3.5" />
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Create Modal -->
    <Modal
      v-model="createModalOpen"
      title="创建新 API Key"
    >
      <div class="space-y-4">
        <div class="space-y-1.5">
          <label class="block text-xs font-semibold text-gray-700 uppercase tracking-wider">
            备注名称 / 标识
          </label>
          <input
            v-model="newKeyName"
            type="text"
            placeholder="例如: dev-client、prod-backend"
            class="w-full px-3.5 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-xs outline-none focus:bg-white focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20 transition-all"
          >
        </div>

        <div class="space-y-1.5">
          <label class="block text-xs font-semibold text-gray-700 uppercase tracking-wider">
            自定义密钥 <span class="text-gray-400 font-normal">(留空将自动生成)</span>
          </label>
          <input
            v-model="customKeyValue"
            type="text"
            placeholder="sk-..."
            class="w-full px-3.5 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-xs font-mono outline-none focus:bg-white focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20 transition-all"
          >
        </div>
      </div>

      <template #footer>
        <Button
          variant="ghost"
          size="sm"
          :disabled="creating"
          @click="createModalOpen = false"
        >
          取消
        </Button>
        <Button
          variant="primary"
          size="sm"
          :loading="creating"
          @click="handleCreateKey"
        >
          <ShieldCheck class="w-3.5 h-3.5" />
          <span>确认创建</span>
        </Button>
      </template>
    </Modal>

    <!-- Edit Name Modal -->
    <Modal
      v-model="editModalOpen"
      title="修改 API Key 备注名"
    >
      <div class="space-y-4">
        <div class="space-y-1.5">
          <label class="block text-xs font-semibold text-gray-700 uppercase tracking-wider">
            备注名称
          </label>
          <input
            v-model="editKeyNameInput"
            type="text"
            class="w-full px-3.5 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-xs outline-none focus:bg-white focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20 transition-all"
          >
        </div>
      </div>

      <template #footer>
        <Button
          variant="ghost"
          size="sm"
          @click="editModalOpen = false"
        >
          取消
        </Button>
        <Button
          variant="primary"
          size="sm"
          :disabled="!editKeyNameInput.trim()"
          @click="handleSaveEditName"
        >
          保存修改
        </Button>
      </template>
    </Modal>
  </div>
</template>
