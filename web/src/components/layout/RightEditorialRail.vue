<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { Copy, Check, ArrowUpRight, Radio } from 'lucide-vue-next'
import { useThemeStore } from '@/stores/theme.ts'
import { useAccountsStore } from '@/stores/accounts.ts'
import { useClipboard } from '@/composables/useClipboard.ts'
import { useToastStore } from '@/stores/toast.ts'

const router = useRouter()
const themeStore = useThemeStore()
const accountsStore = useAccountsStore()
const toast = useToastStore()
const { copy, copied } = useClipboard()

const origin = computed(() => {
  if (typeof window === 'undefined') return 'http://localhost:8080'
  return window.location.origin
})

const openaiBaseUrl = computed(() => `${origin.value}/v1`)
const geminiBaseUrl = computed(() => origin.value)

const poolSummary = computed(() => {
  const list = (accountsStore.accounts || []) as Array<Record<string, any>>
  const total = list.length
  let available = 0
  let cooling = 0
  let expired = 0
  let todayReq = 0

  for (const acc of list) {
    todayReq += Number(acc.today_requests ?? 0)
    if (acc.session_expired) {
      expired++
      continue
    }
    const cd = acc.model_cooldowns ? Object.values(acc.model_cooldowns).some((v) => Number(v) > 0) : false
    if (cd) cooling++
    if (acc.enabled !== false && acc.is_available !== false) available++
  }

  return { total, available, cooling, expired, todayReq }
})

const portraitOpacity = computed(() => {
  if (themeStore.watermarkMode === 'off') return 0
  if (themeStore.watermarkMode === 'soft') return themeStore.isDark ? 0.18 : 0.16
  return themeStore.isDark ? 0.34 : 0.30
})

async function handleCopy(val: string, key: string, label: string) {
  await copy(val, key)
  toast.success(`已复制 ${label}`)
}
</script>

<template>
  <aside
    class="hidden xl:flex w-[300px] shrink-0 border-l flex-col justify-between p-4 sticky top-0 h-screen relative overflow-hidden select-none"
    :style="{
      backgroundColor: 'var(--ed-sidebar-bg)',
      borderColor: 'var(--ed-border)',
      color: 'var(--ed-ink)',
    }"
  >
    <!-- Soft Faded Editorial AI-Girl Watermark inside the 300px Rail -->
    <div
      v-if="themeStore.watermarkMode !== 'off'"
      class="pointer-events-none absolute top-0 right-0 w-[285px] h-[430px] z-0 flex items-start justify-end overflow-hidden"
    >
      <img
        :key="themeStore.activeGirl.id"
        :src="themeStore.activeGirl.adultImg"
        alt=""
        class="h-[410px] w-auto max-w-none object-contain object-top watermark-corner-mask transition-opacity duration-500"
        :class="themeStore.isDark ? '' : 'mix-blend-multiply'"
        :style="{ opacity: portraitOpacity }"
      >
    </div>

    <!-- Top Edition Header & Character Quote -->
    <div class="relative z-10 pt-1.5 space-y-1.5">
      <div class="flex items-center gap-1.5 text-[10px] font-mono font-bold tracking-[0.18em] uppercase">
        <span style="color: var(--ed-accent)">NO.{{ themeStore.activeGirl.no }}</span>
        <span style="color: var(--ed-subtle)">·</span>
        <span style="color: var(--ed-muted)">{{ themeStore.activeGirl.themeName }}</span>
      </div>
      <div class="ed-serif text-[21px] font-bold leading-tight" style="color: var(--ed-ink)">
        {{ themeStore.activeGirl.name }}
      </div>
      <p class="ed-quote text-[12px] leading-relaxed max-w-[128px]" style="color: var(--ed-muted)">
        “{{ themeStore.activeGirl.quote }}”
      </p>
    </div>

    <!-- Bottom Live Telemetry & Quick Endpoints -->
    <div class="relative z-10 space-y-3">
      <!-- Live Pool Health Snapshot -->
      <div
        class="rounded-2xl p-3.5 border space-y-2.5 backdrop-blur-md"
        :style="{ backgroundColor: 'var(--ed-card-glass)', borderColor: 'var(--ed-border)' }"
      >
        <div class="flex items-center justify-between text-xs font-bold">
          <span class="inline-flex items-center gap-1.5" style="color: var(--ed-ink)">
            <Radio class="w-3.5 h-3.5" style="color: var(--ed-accent)" />
            <span>号池实时速览</span>
          </span>
          <button
            type="button"
            class="text-[10.5px] font-mono inline-flex items-center gap-0.5 hover:opacity-80 cursor-pointer"
            style="color: var(--ed-accent)"
            @click="router.push('/accounts')"
          >
            <span>管理</span>
            <ArrowUpRight class="w-3 h-3" />
          </button>
        </div>

        <div class="grid grid-cols-2 gap-2 text-xs">
          <div
            class="rounded-xl px-2.5 py-2 border"
            :style="{ backgroundColor: 'var(--ed-chip)', borderColor: 'var(--ed-border)' }"
          >
            <div class="text-[10px]" style="color: var(--ed-muted)">可用 / 总账号</div>
            <div class="font-mono font-bold text-sm mt-0.5" style="color: var(--ed-ink)">
              {{ poolSummary.available }}<span class="text-[11px] font-normal ml-0.5" style="color: var(--ed-subtle)">/{{ poolSummary.total }}</span>
            </div>
          </div>
          <div
            class="rounded-xl px-2.5 py-2 border"
            :style="{ backgroundColor: 'var(--ed-chip)', borderColor: 'var(--ed-border)' }"
          >
            <div class="text-[10px]" style="color: var(--ed-muted)">今日总调用</div>
            <div class="font-mono font-bold text-sm mt-0.5" style="color: var(--ed-accent)">
              {{ poolSummary.todayReq.toLocaleString() }}
            </div>
          </div>
        </div>

        <div class="flex items-center justify-between text-[11px] font-mono pt-1 border-t" :style="{ borderColor: 'var(--ed-border)', color: 'var(--ed-muted)' }">
          <span>429 冷却: <strong :style="{ color: poolSummary.cooling > 0 ? 'var(--ed-accent)' : 'var(--ed-ink)' }">{{ poolSummary.cooling }}</strong></span>
          <span>失效: <strong :style="{ color: poolSummary.expired > 0 ? '#9e3643' : 'var(--ed-ink)' }">{{ poolSummary.expired }}</strong></span>
        </div>
      </div>

      <!-- Quick Client Endpoints -->
      <div
        class="rounded-2xl p-3.5 border space-y-2 backdrop-blur-md"
        :style="{ backgroundColor: 'var(--ed-card-glass)', borderColor: 'var(--ed-border)' }"
      >
        <div class="flex items-center justify-between text-xs font-bold">
          <span style="color: var(--ed-ink)">客户端快捷接口</span>
          <button
            type="button"
            class="text-[10.5px] font-mono inline-flex items-center gap-0.5 hover:opacity-80 cursor-pointer"
            style="color: var(--ed-accent)"
            @click="router.push('/settings')"
          >
            <span>配置</span>
            <ArrowUpRight class="w-3 h-3" />
          </button>
        </div>

        <button
          type="button"
          class="w-full rounded-xl px-2.5 py-2 border flex items-center justify-between gap-2 text-left hover:opacity-90 transition-opacity cursor-pointer"
          :style="{ backgroundColor: 'var(--ed-chip)', borderColor: 'var(--ed-border)' }"
          :title="`点击复制 OpenAI Base URL: ${openaiBaseUrl}`"
          @click="handleCopy(openaiBaseUrl, 'rail-oa', 'OpenAI Base URL')"
        >
          <div class="min-w-0 flex-1">
            <div class="text-[9.5px] font-mono font-bold uppercase" style="color: var(--ed-accent)">OpenAI /v1</div>
            <div class="text-[11px] font-mono truncate" style="color: var(--ed-ink)">{{ openaiBaseUrl }}</div>
          </div>
          <Check v-if="copied === 'rail-oa'" class="w-3.5 h-3.5 shrink-0" style="color: var(--ed-accent)" />
          <Copy v-else class="w-3.5 h-3.5 shrink-0" style="color: var(--ed-subtle)" />
        </button>

        <button
          type="button"
          class="w-full rounded-xl px-2.5 py-2 border flex items-center justify-between gap-2 text-left hover:opacity-90 transition-opacity cursor-pointer"
          :style="{ backgroundColor: 'var(--ed-chip)', borderColor: 'var(--ed-border)' }"
          :title="`点击复制 Gemini Base URL: ${geminiBaseUrl}`"
          @click="handleCopy(geminiBaseUrl, 'rail-gm', 'Gemini Base URL')"
        >
          <div class="min-w-0 flex-1">
            <div class="text-[9.5px] font-mono font-bold uppercase" style="color: var(--ed-accent)">Gemini Native</div>
            <div class="text-[11px] font-mono truncate" style="color: var(--ed-ink)">{{ geminiBaseUrl }}</div>
          </div>
          <Check v-if="copied === 'rail-gm'" class="w-3.5 h-3.5 shrink-0" style="color: var(--ed-accent)" />
          <Copy v-else class="w-3.5 h-3.5 shrink-0" style="color: var(--ed-subtle)" />
        </button>
      </div>
    </div>
  </aside>
</template>
