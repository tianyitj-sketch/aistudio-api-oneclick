<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import Sidebar from './Sidebar.vue'
import Topbar from './Topbar.vue'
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
  if (themeStore.watermarkMode === 'soft') return themeStore.isDark ? 0.19 : 0.15
  return themeStore.isDark ? 0.34 : 0.28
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
  // Preload all 8 AI-girl portraits gently so switching themes feels instant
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

    <!-- Refined Top-Right Editorial AI-Girl Watermark (Atmospheric, Never Blocks Content) -->
    <div
      v-if="themeStore.watermarkMode !== 'off'"
      class="pointer-events-none fixed top-16 right-0 z-0 hidden md:flex items-start justify-end w-[360px] xl:w-[430px] h-[460px] xl:h-[530px] overflow-hidden select-none transition-opacity duration-500"
    >
      <img
        :key="themeStore.activeGirl.id"
        :src="themeStore.activeGirl.adultImg"
        :alt="themeStore.activeGirl.name"
        class="h-[520px] xl:h-[600px] w-auto max-w-none object-contain object-top watermark-corner-mask transition-opacity duration-500"
        :style="{ opacity: watermarkOpacity, transform: 'translateX(6%)' }"
      >
    </div>

    <ToastContainer />

    <!-- Sidebar -->
    <Sidebar
      :open="sidebarOpen"
      @update:open="sidebarOpen = $event"
      @open-token-modal="tokenModalOpen = true"
    />

    <!-- Main Content Area -->
    <div class="relative z-10 flex-1 lg:pl-64 flex flex-col min-w-0">
      <Topbar
        :title="currentTitle"
        :refreshing="refreshing"
        @toggle-sidebar="sidebarOpen = !sidebarOpen"
        @open-token-modal="tokenModalOpen = true"
        @refresh="handleRefresh"
      />

      <main class="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
        <slot />
      </main>
    </div>

    <!-- Global Token Settings Modal -->
    <TokenSettingsModal v-model="tokenModalOpen" />
  </div>
</template>
