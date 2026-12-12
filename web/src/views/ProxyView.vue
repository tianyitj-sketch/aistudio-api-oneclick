<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { poolApi } from '@/api/pool.ts'
import { useToastStore } from '@/stores/toast.ts'
import type { MihomoGroupInfo, MihomoNodeInfo } from '@/types/pool.ts'
import Button from '@/components/ui/Button.vue'
import {
  CheckCircle2,
  Compass,
  Gauge,
  RefreshCw,
  Save,
  Search,
  Settings2,
  ShieldAlert,
  Wifi,
  Zap,
} from 'lucide-vue-next'

const toast = useToastStore()

const apiUrlInput = ref('http://192.168.5.3:9090')
const secretInput = ref('')
const hasSecret = ref(false)
const showConfigForm = ref(false)

const loading = ref(false)
const savingConfig = ref(false)
const testingGroup = ref(false)
const testingNode = ref<string | null>(null)
const switchingNode = ref<string | null>(null)
const connectError = ref('')

const groups = ref<MihomoGroupInfo[]>([])
const nodesMap = ref<Record<string, MihomoNodeInfo>>({})
const selectedGroupName = ref<string>('')
const searchQuery = ref('')

const visibleGroups = computed(() => groups.value.filter((g) => !g.hidden))

const activeGroup = computed<MihomoGroupInfo | null>(() => {
  if (!visibleGroups.value.length) return null
  return (
    visibleGroups.value.find((g) => g.name === selectedGroupName.value) ||
    visibleGroups.value[0] ||
    null
  )
})

const filteredGroupNodes = computed(() => {
  const grp = activeGroup.value
  if (!grp) return []
  const kw = searchQuery.value.trim().toLowerCase()
  return grp.all
    .filter((name) => !kw || name.toLowerCase().includes(kw))
    .map((name) => {
      const info = nodesMap.value[name]
      return {
        name,
        type: info?.type || 'Proxy',
        delay: info?.delay ?? null,
        isCurrent: grp.now === name,
      }
    })
})

function delayClass(delay: number | null): string {
  if (delay === null || delay <= 0) return 'text-slate-400 border-slate-200 bg-slate-50 dark:border-slate-700 dark:bg-slate-800/70'
  if (delay < 180) return 'text-emerald-700 border-emerald-200 bg-emerald-50 dark:text-emerald-300 dark:border-emerald-400/35 dark:bg-emerald-500/15'
  if (delay < 450) return 'text-amber-700 border-amber-200 bg-amber-50 dark:text-amber-300 dark:border-amber-400/35 dark:bg-amber-500/15'
  return 'text-rose-700 border-rose-200 bg-rose-50 dark:text-rose-300 dark:border-rose-400/35 dark:bg-rose-500/15'
}

async function loadConfig() {
  try {
    const cfg = await poolApi.mihomoConfig()
    apiUrlInput.value = cfg.api_url || 'http://192.168.5.3:9090'
    hasSecret.value = cfg.has_secret
  } catch {
    // ignore
  }
}

async function loadProxies(silent = false) {
  loading.value = true
  connectError.value = ''
  try {
    const res = await poolApi.mihomoProxies()
    groups.value = res.groups || []
    nodesMap.value = res.nodes || {}
    if (!selectedGroupName.value || !groups.value.some((g) => g.name === selectedGroupName.value)) {
      const preferred =
        visibleGroups.value.find((g) => g.selectable && /google|ai|proxy|节点|选择/i.test(g.name)) ||
        visibleGroups.value.find((g) => g.selectable) ||
        visibleGroups.value[0]
      selectedGroupName.value = preferred?.name || ''
    }
    showConfigForm.value = false
    if (!silent) {
      toast.success(`已刷新 ${visibleGroups.value.length} 个策略组`)
    }
  } catch (err) {
    const msg = err instanceof Error ? err.message : '连接 Mihomo 失败'
    connectError.value = msg
    showConfigForm.value = true
    if (!silent) {
      toast.error(msg)
    }
  } finally {
    loading.value = false
  }
}

async function handleSaveConfig(clearSecret = false) {
  savingConfig.value = true
  try {
    const saved = await poolApi.saveMihomoConfig({
      api_url: apiUrlInput.value.trim(),
      secret: clearSecret ? undefined : (secretInput.value || undefined),
      clear_secret: clearSecret,
    })
    hasSecret.value = saved.has_secret
    secretInput.value = ''
    toast.success('Mihomo 控制接口配置已保存，正在连接...')
    await loadProxies(true)
  } catch (err) {
    toast.error(err instanceof Error ? err.message : '保存失败')
  } finally {
    savingConfig.value = false
  }
}

async function handleSelectNode(nodeName: string) {
  const grp = activeGroup.value
  if (!grp) return
  if (!grp.selectable) {
    toast.error(`策略组「${grp.name}」类型为 ${grp.type}，不支持手动切换`)
    return
  }
  if (grp.now === nodeName) return

  switchingNode.value = nodeName
  try {
    await poolApi.mihomoSelect(grp.name, nodeName)
    grp.now = nodeName
    toast.success(`已将「${grp.name}」切换至：${nodeName}`)
  } catch (err) {
    toast.error(err instanceof Error ? err.message : '切换节点失败')
  } finally {
    switchingNode.value = null
  }
}

async function handleTestGroupDelay() {
  const grp = activeGroup.value
  if (!grp) return
  testingGroup.value = true
  try {
    const res = await poolApi.mihomoDelay({ group: grp.name, timeout_ms: 5000 })
    const delays = res.delays || {}
    for (const [name, ms] of Object.entries(delays)) {
      if (!nodesMap.value[name]) {
        nodesMap.value[name] = { name, type: 'Proxy', delay: ms, alive: true, udp: false }
      } else {
        nodesMap.value[name] = { ...nodesMap.value[name], delay: ms }
      }
    }
    toast.success(`分组「${grp.name}」测速完成（响应 ${Object.keys(delays).length} 个节点）`)
  } catch (err) {
    toast.error(err instanceof Error ? err.message : '分组测速失败')
  } finally {
    testingGroup.value = false
  }
}

async function handleTestSingleNode(nodeName: string) {
  testingNode.value = nodeName
  try {
    const res = await poolApi.mihomoDelay({ node: nodeName, timeout_ms: 5000 })
    const ms = typeof res.delay === 'number' && res.delay > 0 ? res.delay : null
    if (nodesMap.value[nodeName]) {
      nodesMap.value[nodeName] = { ...nodesMap.value[nodeName], delay: ms }
    }
    if (ms !== null) {
      toast.success(`${nodeName}：${ms} ms`)
    } else {
      toast.error(`${nodeName}：超时或不可达`)
    }
  } catch (err) {
    toast.error(err instanceof Error ? err.message : '测速失败')
  } finally {
    testingNode.value = null
  }
}

onMounted(async () => {
  await loadConfig()
  await loadProxies(true)
})
</script>

<template>
  <div class="space-y-5">
    <!-- 顶部主状态卡 -->
    <div class="relative overflow-hidden rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs space-y-4">
      <div class="pointer-events-none absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-sky-400 via-indigo-500 to-emerald-400 dark:from-cyan-400 dark:via-indigo-500 dark:to-purple-500" />

      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 rounded-xl bg-gradient-to-br from-sky-500 to-indigo-600 dark:from-cyan-400 dark:to-purple-600 text-white flex items-center justify-center shadow-md">
            <Compass class="w-5 h-5" />
          </div>
          <div>
            <div class="flex flex-wrap items-center gap-2">
              <h2 class="text-lg font-black tracking-tight grad-title">
                Mihomo 代理节点管理
              </h2>
              <span
                class="inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold"
                :class="!connectError && visibleGroups.length
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                  : 'border-amber-200 bg-amber-50 text-amber-700'"
              >
                <CheckCircle2 v-if="!connectError && visibleGroups.length" class="w-3 h-3" />
                <ShieldAlert v-else class="w-3 h-3" />
                {{ !connectError && visibleGroups.length ? `已连接 · ${visibleGroups.length} 个策略组` : '未连接' }}
              </span>
            </div>
            <p class="mt-0.5 text-xs text-slate-500">
              直接由网关内网代理访问你的 Mihomo 控制接口（无需公网暴露 9090 端口），出门用手机也能安全切节点、测延迟。
            </p>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" @click="showConfigForm = !showConfigForm">
            <Settings2 class="w-3.5 h-3.5" />
            <span>{{ showConfigForm ? '收起连接配置' : '连接配置' }}</span>
          </Button>
          <Button variant="outline" size="sm" :loading="loading" @click="loadProxies(false)">
            <RefreshCw class="w-3.5 h-3.5" />
            <span>刷新节点</span>
          </Button>
        </div>
      </div>

      <!-- 连接配置区（未连接或点击配置时展开） -->
      <div
        v-if="showConfigForm || connectError"
        class="rounded-xl border border-slate-200/80 bg-slate-50/75 p-4 space-y-3"
      >
        <div v-if="connectError" class="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {{ connectError }}
        </div>

        <div class="grid grid-cols-1 md:grid-cols-12 gap-3 items-end text-xs">
          <div class="md:col-span-5 space-y-1">
            <label class="block font-semibold text-slate-700">Mihomo 外部控制地址（external-controller）</label>
            <input
              v-model="apiUrlInput"
              type="text"
              placeholder="http://192.168.5.3:9090"
              class="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-brand-500"
            >
          </div>

          <div class="md:col-span-4 space-y-1">
            <label class="block font-semibold text-slate-700">
              Secret 密钥
              <span class="font-normal text-slate-400">
                {{ hasSecret ? '（已保存，留空则保持不变）' : '（无密码则留空）' }}
              </span>
            </label>
            <input
              v-model="secretInput"
              type="password"
              :placeholder="hasSecret ? '••••••••（留空不修改）' : '若 Mihomo 未设 secret 可直接留空'"
              class="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 font-mono text-xs outline-none focus:border-brand-500"
            >
          </div>

          <div class="md:col-span-3 flex items-center gap-2">
            <Button variant="primary" size="sm" class="flex-1 justify-center" :loading="savingConfig" @click="handleSaveConfig(false)">
              <Save class="w-3.5 h-3.5" />
              <span>保存并连接</span>
            </Button>
            <Button v-if="hasSecret" variant="outline" size="sm" :disabled="savingConfig" @click="handleSaveConfig(true)">
              清除密钥
            </Button>
          </div>
        </div>
      </div>
    </div>

    <!-- 策略组选择 + 节点卡片网格 -->
    <div v-if="visibleGroups.length" class="space-y-4">
      <!-- 策略组切换标签 -->
      <div class="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-2xs space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="text-xs font-bold text-slate-700 flex items-center gap-1.5">
            <Wifi class="w-3.5 h-3.5 text-brand-600" />
            <span>策略组（点击选择）</span>
          </div>
          <span v-if="activeGroup" class="text-[11px] font-mono text-slate-500">
            当前组：<b>{{ activeGroup.name }}</b> · 类型：{{ activeGroup.type }} · 当前节点：<b class="text-brand-600">{{ activeGroup.now || '-' }}</b>
          </span>
        </div>

        <div class="flex flex-wrap gap-2">
          <button
            v-for="grp in visibleGroups"
            :key="grp.name"
            type="button"
            class="inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-xs transition-all cursor-pointer"
            :class="activeGroup?.name === grp.name
              ? 'border-brand-500 bg-brand-50 text-brand-800 font-bold shadow-2xs'
              : 'border-slate-200 bg-slate-50/70 text-slate-600 hover:bg-slate-100'"
            @click="selectedGroupName = grp.name"
          >
            <span>{{ grp.name }}</span>
            <span class="rounded-md bg-white/80 dark:bg-slate-900/80 px-1.5 py-0.5 font-mono text-[10px] text-slate-500 max-w-[120px] truncate">
              {{ grp.now || '-' }}
            </span>
          </button>
        </div>
      </div>

      <!-- 节点列表工具栏 + 卡片 -->
      <div v-if="activeGroup" class="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="flex flex-wrap items-center gap-2">
            <div class="relative">
              <Search class="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                v-model="searchQuery"
                type="text"
                placeholder="筛选节点名（如 日本 / 新加坡 / 美国）"
                class="w-64 rounded-xl border border-slate-200 bg-slate-50 pl-8 pr-3 py-1.5 text-xs outline-none focus:bg-white focus:border-brand-500"
              >
            </div>
            <span class="text-xs text-slate-500 font-mono">
              共 {{ filteredGroupNodes.length }} 个节点
            </span>
            <span
              v-if="!activeGroup.selectable"
              class="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-[11px] text-amber-700"
            >
              该组为自动策略（{{ activeGroup.type }}），仅查看不可手动切换
            </span>
          </div>

          <Button
            variant="primary"
            size="sm"
            :loading="testingGroup"
            @click="handleTestGroupDelay"
          >
            <Gauge class="w-3.5 h-3.5" />
            <span>一键全组测速</span>
          </Button>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
          <div
            v-for="node in filteredGroupNodes"
            :key="node.name"
            role="button"
            tabindex="0"
            class="group relative rounded-xl border p-3.5 transition-all flex flex-col justify-between gap-2.5"
            :class="[
              activeGroup.selectable ? 'cursor-pointer hover:-translate-y-0.5' : 'cursor-default',
              node.isCurrent
                ? 'border-brand-500 bg-brand-50/70 ring-1 ring-brand-400/40 shadow-sm'
                : 'border-slate-200/80 bg-slate-50/60 hover:border-brand-300 hover:bg-white',
            ]"
            @click="handleSelectNode(node.name)"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <div class="text-xs font-bold text-slate-900 break-all leading-snug">
                  {{ node.name }}
                </div>
                <div class="text-[10px] font-mono text-slate-400 mt-1">
                  {{ node.type }}
                </div>
              </div>
              <span
                v-if="node.isCurrent"
                class="shrink-0 inline-flex items-center gap-1 rounded-full bg-brand-600 text-white px-2 py-0.5 text-[10px] font-bold shadow-xs"
              >
                <Zap class="w-2.5 h-2.5" />使用中
              </span>
              <span
                v-else-if="switchingNode === node.name"
                class="shrink-0 text-[10px] font-mono text-brand-600"
              >
                切换中...
              </span>
            </div>

            <div class="flex items-center justify-between gap-2 pt-1 border-t border-slate-200/60">
              <span
                class="rounded-md border px-2 py-0.5 font-mono text-[11px] font-bold"
                :class="delayClass(node.delay)"
              >
                {{ node.delay ? `${node.delay} ms` : '未测速' }}
              </span>
              <button
                type="button"
                class="text-[11px] font-medium text-slate-600 dark:text-slate-300 hover:text-brand-600 dark:hover:text-cyan-300 px-2 py-0.5 rounded-md hover:bg-slate-200/60 dark:hover:bg-slate-700/70 transition-colors cursor-pointer"
                :disabled="testingNode === node.name"
                @click.stop="handleTestSingleNode(node.name)"
              >
                {{ testingNode === node.name ? '测速中...' : '测速' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
