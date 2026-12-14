<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth.ts'
import { useThemeStore } from '@/stores/theme.ts'
import { useToastStore } from '@/stores/toast.ts'
import ToastContainer from '@/components/ui/ToastContainer.vue'
import { Lock, Eye, EyeOff, ShieldCheck, AlertCircle, RotateCw } from 'lucide-vue-next'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const themeStore = useThemeStore()
const toast = useToastStore()

const inputToken = ref('')
const showPassword = ref(false)
const loading = ref(false)
const errorMsg = ref('')

onMounted(async () => {
  if (authStore.token) {
    inputToken.value = authStore.token
    loading.value = true
    const ok = await authStore.login(authStore.token)
    loading.value = false
    if (ok) {
      const redirect = (route.query.redirect as string) || '/'
      router.replace(redirect)
    }
  }
})

async function handleLogin() {
  const token = inputToken.value.trim()
  if (!token) {
    errorMsg.value = '请输入控制台访问密码'
    return
  }

  errorMsg.value = ''
  loading.value = true

  try {
    const ok = await authStore.login(token)
    if (ok) {
      toast.success('登录成功')
      const redirect = (route.query.redirect as string) || '/'
      router.replace(redirect)
    } else {
      errorMsg.value = '密码错误或无权访问'
      toast.error('密码校验失败，请检查后重试')
    }
  } catch {
    errorMsg.value = '网络请求异常，请检查服务状态'
    toast.error('登录异常')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div
    class="relative min-h-screen flex flex-col lg:flex-row overflow-hidden transition-colors duration-400"
    :style="{ backgroundColor: 'var(--ed-bg)', color: 'var(--ed-ink)' }"
  >
    <ToastContainer />

    <!-- Subtle Washi Paper Grain -->
    <div
      class="pointer-events-none fixed inset-0 z-0 ed-paper-grain"
      :style="{ opacity: themeStore.isDark ? 0.04 : 0.032 }"
    />

    <!-- LEFT: Tokyo Editorial AI-Girl Poster (Unobstructed, Click to Switch 8 Themes!) -->
    <aside
      class="relative z-10 w-full lg:w-[400px] xl:w-[450px] shrink-0 lg:h-screen border-b lg:border-b-0 lg:border-r flex flex-col justify-between pt-5 px-6 pb-3 lg:pt-7 lg:px-8 lg:pb-0 overflow-hidden select-none transition-all duration-500"
      :style="{ background: themeStore.activeGirl.vars['--ed-poster-bg'], borderColor: 'var(--ed-border)' }"
    >
      <!-- Vertical Issue Watermark Behind Portrait -->
      <div
        class="hidden lg:flex absolute top-20 right-4 z-0 pointer-events-none flex-col items-center gap-3"
        :style="{ color: 'var(--ed-ink)', opacity: themeStore.isDark ? 0.075 : 0.065 }"
      >
        <span class="ed-watermark text-[52px] font-bold uppercase">{{ themeStore.activeGirl.id }}</span>
        <span class="text-[10px] font-mono font-bold tracking-[0.26em]">VOL.{{ themeStore.activeGirl.no }}</span>
      </div>

      <!-- Top Character Switcher -->
      <div class="relative z-20 flex items-center justify-between gap-2">
        <button
          type="button"
          class="inline-flex items-center gap-2 cursor-pointer hover:opacity-80 text-left"
          title="点击切换下一位 AI 娘与配色主题"
          @click="themeStore.nextGirl()"
        >
          <span class="w-2.5 h-2.5 rounded-full" :style="{ backgroundColor: themeStore.activeGirl.dotColor }" />
          <span class="ed-serif text-[17px] font-bold" style="color: var(--ed-ink)">
            {{ themeStore.activeGirl.name }}
          </span>
          <span class="text-[11px]" style="color: var(--ed-muted)">
            {{ themeStore.activeGirl.themeName }}
          </span>
        </button>

        <button
          type="button"
          class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full border text-[10.5px] font-mono font-bold cursor-pointer hover:opacity-85"
          :style="{
            backgroundColor: 'var(--ed-glass)',
            borderColor: 'var(--ed-border)',
            color: 'var(--ed-ink)',
          }"
          @click="themeStore.nextGirl()"
        >
          <RotateCw class="w-3 h-3" style="color: var(--ed-accent)" />
          <span>{{ themeStore.activeGirl.no }}/08</span>
        </button>
      </div>

      <!-- Desktop Quote + Portrait -->
      <div class="hidden lg:flex flex-1 min-h-0 flex-col justify-end relative mt-6">
        <p
          class="relative z-20 ed-quote text-[15px] leading-[1.75] pl-3.5 mb-3 cursor-pointer"
          style="border-left: 2px solid var(--ed-accent); color: var(--ed-ink)"
          @click="themeStore.nextGirl()"
        >
          “{{ themeStore.activeGirl.loginQuote }}”
        </p>

        <div class="relative z-10 w-full h-[64vh] max-h-[620px] flex items-end justify-center">
          <img
            :key="themeStore.activeGirl.id"
            :src="themeStore.activeGirl.adultImg"
            :alt="themeStore.activeGirl.name"
            class="h-full w-auto max-w-none object-contain object-bottom poster-mask cursor-pointer"
            :style="{ opacity: themeStore.isDark ? 0.94 : 0.92 }"
            @click="themeStore.nextGirl()"
          >
        </div>
      </div>

      <!-- Mobile Compact Row -->
      <div class="lg:hidden relative z-10 flex items-center gap-3 mt-3">
        <img
          :src="themeStore.activeGirl.adultImg"
          :alt="themeStore.activeGirl.name"
          class="w-14 h-18 object-contain object-top shrink-0 cursor-pointer"
          @click="themeStore.nextGirl()"
        >
        <p
          class="ed-quote text-xs leading-relaxed pl-2.5"
          style="border-left: 2px solid var(--ed-accent); color: var(--ed-ink)"
        >
          “{{ themeStore.activeGirl.loginQuote }}”
        </p>
      </div>
    </aside>

    <!-- RIGHT: Clean Warm-Paper Login Workspace -->
    <main class="relative z-10 flex-1 flex items-center justify-center p-6 sm:p-10">
      <div
        class="w-full max-w-md rounded-3xl border p-8 sm:p-10 space-y-6 transition-all"
        :style="{
          backgroundColor: 'var(--ed-card)',
          borderColor: 'var(--ed-border)',
        }"
      >
        <div class="space-y-2">
          <div class="flex items-center gap-2.5">
            <div
              class="w-9 h-9 rounded-xl flex items-center justify-center border"
              :style="{
                backgroundColor: 'var(--ed-accent-soft)',
                borderColor: 'var(--ed-border)',
                color: 'var(--ed-accent)',
              }"
            >
              <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none">
                <circle cx="12" cy="12" r="9" stroke="currentColor" stroke-opacity="0.32" stroke-width="1.5" stroke-dasharray="3 2.5" />
                <path d="M12 3.6c.75 4.2 4.2 7.65 8.4 8.4-4.2.75-7.65 4.2-8.4 8.4-.75-4.2-4.2-7.65-8.4-8.4 4.2-.75 7.65-4.2 8.4-8.4Z" fill="currentColor" />
              </svg>
            </div>
            <span class="text-[10.5px] font-mono tracking-[0.2em] uppercase" style="color: var(--ed-subtle)">
              AI STUDIO · ZNAS GATEWAY
            </span>
          </div>
          <h1 class="ed-serif text-3xl font-bold tracking-tight" style="color: var(--ed-ink)">
            控制台登录
          </h1>
          <p class="text-xs leading-relaxed" style="color: var(--ed-muted)">
            输入网关管理密码以查看模型额度、号池调度、Cookie 保活与代理节点
          </p>
        </div>

        <!-- Error Alert -->
        <div
          v-if="errorMsg"
          class="p-3.5 bg-rose-500/12 border border-rose-500/35 rounded-xl text-xs font-medium text-rose-600 dark:text-rose-300 flex items-start gap-2.5"
        >
          <AlertCircle class="w-4 h-4 shrink-0 mt-0.5" />
          <span>{{ errorMsg }}</span>
        </div>

        <!-- Form -->
        <form class="space-y-5" @submit.prevent="handleLogin">
          <div class="space-y-1.5">
            <label class="block text-xs font-bold tracking-wider uppercase" style="color: var(--ed-muted)">
              访问密码
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none" style="color: var(--ed-subtle)">
                <Lock class="w-4 h-4" />
              </div>
              <input
                v-model="inputToken"
                :type="showPassword ? 'text' : 'password'"
                placeholder="输入控制台管理密码"
                autocomplete="current-password"
                autofocus
                class="w-full pl-10 pr-10 py-3 rounded-xl border text-sm outline-none transition-all font-mono"
                :style="{
                  backgroundColor: 'var(--ed-input-bg)',
                  borderColor: 'var(--ed-border)',
                  color: 'var(--ed-ink)',
                }"
              >
              <button
                type="button"
                class="absolute inset-y-0 right-0 pr-3.5 flex items-center cursor-pointer transition-opacity hover:opacity-80"
                style="color: var(--ed-subtle)"
                @click="showPassword = !showPassword"
              >
                <EyeOff v-if="showPassword" class="w-4 h-4" />
                <Eye v-else class="w-4 h-4" />
              </button>
            </div>
          </div>

          <button
            type="submit"
            :disabled="loading || !inputToken.trim()"
            class="w-full py-3 rounded-xl text-sm font-bold flex items-center justify-center gap-2 cursor-pointer transition-opacity hover:opacity-90 disabled:opacity-45"
            :style="{
              backgroundColor: 'var(--ed-btn-bg)',
              color: 'var(--ed-btn-ink)',
            }"
          >
            <ShieldCheck class="w-4 h-4" />
            <span>{{ loading ? '验证中...' : '进入号池控制台' }}</span>
          </button>
        </form>
      </div>
    </main>
  </div>
</template>
