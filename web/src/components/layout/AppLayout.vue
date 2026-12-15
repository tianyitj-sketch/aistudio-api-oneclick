<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { Menu, RefreshCw } from 'lucide-vue-next'
import Sidebar from './Sidebar.vue'
import RightEditorialRail from './RightEditorialRail.vue'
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

    <!-- Plan C: Full-Width 3-Column Compact Hybrid (Left 236px Sidebar + Center Fluid Workspace + Right 300px Faded Editorial Rail) -->
    <div class="relative z-10 w-full min-h-screen flex">
      <!-- Left Sidebar (236px) -->
      <Sidebar
        :open="sidebarOpen"
        :refreshing="refreshing"
        @update:open="sidebarOpen = $event"
        @open-token-modal="tokenModalOpen = true"
        @refresh="handleRefresh"
      />

      <!-- Center Main Workspace -->
      <div class="relative z-10 flex-1 flex flex-col min-w-0">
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
          <!-- Subtle Editorial Ambient Glows -->
          <div
            class="pointer-events-none fixed top-[-120px] right-[240px] w-[520px] h-[520px] rounded-full blur-[120px] z-0 transition-colors duration-700"
            :style="{ backgroundColor: 'var(--ed-accent)', opacity: themeStore.isDark ? 0.08 : 0.06 }"
          />

          <main class="relative z-10 w-full p-5 sm:p-6 lg:p-8">
            <slot />
          </main>
        </div>
      </div>

      <!-- Right Permanent 300px Faded Editorial & Live Telemetry Rail (xl+ wide screens) -->
      <RightEditorialRail />
    </div>

    <!-- Global Token Settings Modal -->
    <TokenSettingsModal v-model="tokenModalOpen" />
  </div>
</template>
