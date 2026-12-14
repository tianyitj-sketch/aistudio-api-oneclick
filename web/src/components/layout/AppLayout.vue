<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { Menu, RefreshCw } from 'lucide-vue-next'
import Sidebar from './Sidebar.vue'
import TokenSettingsModal from '@/components/modals/TokenSettingsModal.vue'
import ToastContainer from '@/components/ui/ToastContainer.vue'
import { useAccountsStore } from '@/stores/accounts.ts'
import { useSystemStore } from '@/stores/system.ts'
import { useToastStore } from '@/stores/toast.ts'
import { useThemeStore } from '@/stores/theme.ts'
import { AI_GIRL_THEMES } from '@/themes/aiGirls.ts'

const route = useRoute()
const accountsStore = useAccountsStore()
const systemStore = useSystemStore()
const toast = useToastStore()
const themeStore = useThemeStore()

const sidebarOpen = ref(false)
const tokenModalOpen = ref(false)
const refreshing = ref(false)

const currentTitle = computed(() => {
  const t = route.meta.title
  return typeof t === 'string' ? t.replace(' - AI Studio Proxy', '') : 'AI Studio Proxy'
})

const watermarkOpacity = computed(() => {
  if (themeStore.watermarkMode === 'off') return 0
  if (themeStore.watermarkMode === 'soft') return themeStore.isDark ? 0.14 : 0.12
  return themeStore.isDark ? 0.26 : 0.22
})

async function handleRefresh() {
  if (refreshing.value) return
  refreshing.value = true
  try {
    await Promise.allSettled([
      accountsStore.fetchAll(),
      systemStore.fetchStats(),
      systemStore.fetchRotation(),
      systemStore.checkHealth(),
    ])
    toast.success('数据已刷新')
  } finally {
    refreshing.value = false
  }
}

onMounted(() => {
  setTimeout(() => {
    for (const girl of AI_GIRL_THEMES) {
      const img = new Image()
      img.src = girl.adultImg
    }
  }, 800)
})
</script>

<template>
  <div class="relative min-h-screen bg-transparent flex overflow-x-hidden">
    <!-- Subtle Washi Paper Grain -->
    <div
      class="pointer-events-none fixed inset-0 z-0 ed-paper-grain"
      :style="{ opacity: themeStore.isDark ? 0.04 : 0.032 }"
    />

    <ToastContainer />

    <!-- Sidebar (236px) -->
    <Sidebar
      :open="sidebarOpen"
      :refreshing="refreshing"
      @update:open="sidebarOpen = $event"
      @open-token-modal="tokenModalOpen = true"
      @refresh="handleRefresh"
    />

    <!-- Right Workspace: Mobile-only compact header, ZERO desktop topbar so watermark breathes cleanly -->
    <div class="relative z-10 flex-1 lg:pl-[236px] flex flex-col min-w-0">
      <!-- Mobile-only header -->
      <header
        class="lg:hidden h-14 px-4 border-b backdrop-blur-xl flex items-center justify-between sticky top-0 z-30"
        :style="{ backgroundColor: 'var(--ed-glass)', borderColor: 'var(--ed-border)' }"
      >
        <div class="flex items-center gap-2.5 min-w-0">
          <button
            type="button"
            class="p-1.5 rounded-lg cursor-pointer"
            style="color: var(--ed-ink)"
            @click="sidebarOpen = true"
          >
            <Menu class="w-5 h-5" />
          </button>
          <span class="ed-serif font-bold text-base truncate" style="color: var(--ed-ink)">
            {{ currentTitle }}
          </span>
        </div>
        <button
          type="button"
          class="p-1.5 rounded-full border cursor-pointer"
          :style="{ backgroundColor: 'var(--ed-chip)', borderColor: 'var(--ed-border)', color: 'var(--ed-ink)' }"
          @click="handleRefresh"
        >
          <RefreshCw class="w-3.5 h-3.5" :class="{ 'animate-spin': refreshing }" />
        </button>
      </header>

      <div class="relative flex-1 overflow-x-clip">
        <main class="relative p-5 sm:p-7 lg:p-9 max-w-[1020px] w-full mx-auto">
          <!-- Integrated Editorial Watermark: anchored directly to the UI container so left skirt/shoulder weaves behind the frosted card edge while head/face sit 100% clear to the right of the header button -->
          <div
            v-if="themeStore.watermarkMode !== 'off'"
            class="pointer-events-none absolute top-1 right-0 lg:-right-20 xl:-right-32 w-[340px] h-[460px] z-0 hidden md:flex items-start justify-end overflow-visible select-none"
          >
            <img
              :key="themeStore.activeGirl.id"
              :src="themeStore.activeGirl.adultImg"
              alt=""
              class="h-[460px] w-auto max-w-none object-contain object-top watermark-corner-mask transition-opacity duration-500"
              :class="themeStore.isDark ? '' : 'mix-blend-multiply'"
              :style="{ opacity: watermarkOpacity }"
            >
          </div>

          <div class="relative z-10">
            <slot />
          </div>
        </main>
      </div>
    </div>

    <!-- Global Token Settings Modal -->
    <TokenSettingsModal v-model="tokenModalOpen" />
  </div>
</template>
