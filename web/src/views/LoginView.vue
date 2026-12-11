<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth.ts'
import { useThemeStore, type ThemePreference } from '@/stores/theme.ts'
import { useToastStore } from '@/stores/toast.ts'
import Button from '@/components/ui/Button.vue'
import ToastContainer from '@/components/ui/ToastContainer.vue'
import { Lock, Eye, EyeOff, ShieldCheck, AlertCircle, Sun, Moon, Clock, Sparkles } from 'lucide-vue-next'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const themeStore = useThemeStore()
const toast = useToastStore()

const inputToken = ref('')
const showPassword = ref(false)
const loading = ref(false)
const errorMsg = ref('')

const THEME_MODES: { id: ThemePreference; label: string }[] = [
  { id: 'auto', label: '自动' },
  { id: 'light', label: '白天' },
  { id: 'dark', label: '夜晚' },
]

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
  <div class="relative min-h-screen overflow-hidden bg-transparent flex flex-col justify-center items-center p-4 sm:p-6">
    <ToastContainer />

    <!-- 动态环境柔光球 -->
    <div class="pointer-events-none fixed inset-0 overflow-hidden -z-10">
      <div
        class="animate-float-slow absolute -top-24 left-1/2 -translate-x-1/2 h-96 w-96 rounded-full blur-3xl opacity-35 dark:opacity-25"
        :style="{ background: themeStore.isDark ? 'radial-gradient(circle, #22d3ee, transparent 70%)' : 'radial-gradient(circle, #38bdf8, transparent 70%)' }"
      />
      <div
        class="animate-float-slow absolute bottom-[-100px] right-[12%] h-80 w-80 rounded-full blur-3xl opacity-30 dark:opacity-25"
        style="animation-delay: -4s;"
        :style="{ background: themeStore.isDark ? 'radial-gradient(circle, #a855f7, transparent 70%)' : 'radial-gradient(circle, #6366f1, transparent 70%)' }"
      />
    </div>

    <!-- 右上角昼夜三态切换 -->
    <div
      class="fixed top-4 right-4 inline-flex items-center p-0.5 rounded-xl border backdrop-blur-xl text-xs font-semibold shadow-sm"
      :class="themeStore.isDark
        ? 'bg-slate-900/85 border-cyan-400/25'
        : 'bg-white/80 border-white/95'"
    >
      <button
        v-for="m in THEME_MODES"
        :key="m.id"
        type="button"
        class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg transition-all cursor-pointer"
        :class="themeStore.preference === m.id
          ? (themeStore.isDark ? 'bg-cyan-500/25 text-cyan-200' : 'bg-gradient-to-r from-sky-500 to-indigo-600 text-white shadow-xs')
          : (themeStore.isDark ? 'text-slate-400 hover:text-slate-200' : 'text-slate-600 hover:text-slate-900')"
        @click="themeStore.setTheme(m.id)"
      >
        <Clock v-if="m.id === 'auto'" class="w-3.5 h-3.5" />
        <Sun v-else-if="m.id === 'light'" class="w-3.5 h-3.5" />
        <Moon v-else class="w-3.5 h-3.5" />
        <span>{{ m.label }}</span>
      </button>
    </div>

    <!-- 玻璃拟态登录卡片（白天冰川 / 夜晚深空赛博指挥舱） -->
    <div class="relative overflow-hidden w-full max-w-md bg-white rounded-3xl p-8 sm:p-10 transition-all">
      <div
        class="pointer-events-none absolute inset-x-0 top-0 h-1"
        :class="themeStore.isDark
          ? 'bg-gradient-to-r from-cyan-400 via-indigo-500 to-purple-500'
          : 'bg-gradient-to-r from-sky-400 via-indigo-500 to-violet-500'"
      />

      <!-- Header / Logo -->
      <div class="text-center mb-8">
        <div
          class="relative w-16 h-16 text-white rounded-2xl flex items-center justify-center mx-auto mb-4 shadow-xl ring-4"
          :class="themeStore.isDark
            ? 'bg-gradient-to-br from-cyan-400 via-indigo-500 to-purple-600 shadow-cyan-500/30 ring-cyan-400/15'
            : 'bg-gradient-to-br from-sky-500 via-indigo-500 to-violet-600 shadow-indigo-500/30 ring-indigo-500/15'"
        >
          <Sparkles class="w-7 h-7" />
        </div>
        <h1 class="text-2xl font-black tracking-tight grad-title">
          {{ themeStore.isDark ? 'AI STUDIO COMMAND' : 'AI Studio Proxy' }}
        </h1>
        <p class="text-xs font-mono text-slate-500 dark:text-slate-400 mt-1.5">
          {{ themeStore.isDark ? 'OBSIDIAN NIGHT MODE · 请输入管理密码解锁' : 'GLACIER DAY MODE · 私人多账号智能网关' }}
        </p>
      </div>

      <!-- Error Alert -->
      <div
        v-if="errorMsg"
        class="mb-6 p-3.5 bg-rose-50 border border-rose-200/80 rounded-xl text-xs font-medium text-rose-800 flex items-start gap-2.5 animate-shake"
      >
        <AlertCircle class="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
        <span>{{ errorMsg }}</span>
      </div>

      <!-- Form -->
      <form
        class="space-y-5"
        @submit.prevent="handleLogin"
      >
        <div class="space-y-1.5">
          <label class="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
            访问密码
          </label>
          <div class="relative">
            <div class="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
              <Lock class="w-4 h-4" />
            </div>
            <input
              v-model="inputToken"
              :type="showPassword ? 'text' : 'password'"
              placeholder="输入控制台管理密码"
              autocomplete="current-password"
              autofocus
              class="w-full pl-10 pr-10 py-3 bg-slate-50/90 dark:bg-slate-950/75 border border-slate-200 dark:border-cyan-500/30 rounded-xl text-sm outline-none focus:bg-white dark:focus:bg-slate-900 focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20 transition-all font-mono"
            >
            <button
              type="button"
              class="absolute inset-y-0 right-0 pr-3.5 flex items-center text-slate-400 hover:text-slate-600 dark:hover:text-cyan-300 transition-colors cursor-pointer"
              @click="showPassword = !showPassword"
            >
              <EyeOff v-if="showPassword" class="w-4 h-4" />
              <Eye v-else class="w-4 h-4" />
            </button>
          </div>
        </div>

        <Button
          type="submit"
          variant="primary"
          size="lg"
          class="w-full justify-center text-sm font-bold"
          :loading="loading"
          :disabled="!inputToken.trim()"
        >
          <ShieldCheck class="w-4 h-4" />
          <span>{{ themeStore.isDark ? '解锁指挥舱' : '安全登录' }}</span>
        </Button>
      </form>
    </div>
  </div>
</template>
