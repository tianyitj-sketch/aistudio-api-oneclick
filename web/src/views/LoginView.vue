<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth.ts'
import { ACCENT_OPTIONS, useThemeStore } from '@/stores/theme.ts'
import { useToastStore } from '@/stores/toast.ts'
import Button from '@/components/ui/Button.vue'
import ToastContainer from '@/components/ui/ToastContainer.vue'
import { Lock, Eye, EyeOff, ShieldCheck, AlertCircle, Sun, Moon, Sparkles } from 'lucide-vue-next'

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
  <div class="relative min-h-screen overflow-hidden bg-transparent flex flex-col justify-center items-center p-4 sm:p-6">
    <ToastContainer />

    <!-- 动态环境柔光球 -->
    <div class="pointer-events-none fixed inset-0 overflow-hidden -z-10">
      <div
        class="animate-float-slow absolute -top-24 left-1/2 -translate-x-1/2 h-80 w-80 rounded-full blur-3xl opacity-30 dark:opacity-25"
        style="background: radial-gradient(circle, var(--color-brand-400), transparent 70%);"
      />
      <div
        class="animate-float-slow absolute bottom-[-100px] right-[12%] h-72 w-72 rounded-full blur-3xl opacity-25 dark:opacity-20"
        style="animation-delay: -4s; background: radial-gradient(circle, #38bdf8, transparent 70%);"
      />
    </div>

    <!-- 右上角主题色 + 亮暗切换 -->
    <div class="fixed top-4 right-4 flex items-center gap-2">
      <div class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-slate-200/80 dark:border-slate-700/80 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md shadow-xs">
        <button
          v-for="opt in ACCENT_OPTIONS"
          :key="opt.id"
          type="button"
          class="w-3.5 h-3.5 rounded-full transition-all cursor-pointer"
          :class="themeStore.accent === opt.id
            ? 'scale-115 ring-2 ring-offset-2 ring-slate-400/70 dark:ring-slate-300/70 dark:ring-offset-slate-900'
            : 'opacity-65 hover:opacity-100 hover:scale-110'"
          :style="{ backgroundColor: opt.swatch }"
          :title="`主题色：${opt.label}`"
          @click="themeStore.setAccent(opt.id)"
        />
      </div>

      <button
        type="button"
        class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200/80 dark:border-slate-700/80 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md text-xs font-medium text-slate-700 dark:text-slate-200 hover:border-brand-300 transition-all cursor-pointer shadow-xs"
        @click="themeStore.toggleTheme()"
      >
        <Sun v-if="themeStore.isDark" class="w-3.5 h-3.5 text-amber-400" />
        <Moon v-else class="w-3.5 h-3.5 text-brand-600" />
        <span>{{ themeStore.isDark ? '夜间模式' : '白天模式' }}</span>
      </button>
    </div>

    <!-- 玻璃拟态登录卡片 -->
    <div class="w-full max-w-md bg-white/88 dark:bg-slate-900/85 backdrop-blur-2xl rounded-3xl shadow-2xl shadow-slate-900/10 dark:shadow-black/50 border border-slate-200/80 dark:border-slate-700/60 p-8 sm:p-10 transition-all">
      <!-- Header / Logo -->
      <div class="text-center mb-8">
        <div class="relative w-16 h-16 bg-gradient-to-br from-brand-500 via-brand-600 to-sky-500 text-white rounded-2xl flex items-center justify-center mx-auto mb-4 shadow-lg shadow-brand-500/30 ring-4 ring-brand-500/15">
          <Sparkles class="w-7 h-7" />
        </div>
        <h1 class="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
          AI Studio Proxy
        </h1>
        <p class="text-xs text-slate-500 dark:text-slate-400 mt-1.5">
          私人多账号智能网关 · 请输入管理密码解锁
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
              class="w-full pl-10 pr-10 py-3 bg-slate-50/90 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-700 rounded-xl text-sm outline-none focus:bg-white dark:focus:bg-slate-900 focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20 transition-all font-mono"
            >
            <button
              type="button"
              class="absolute inset-y-0 right-0 pr-3.5 flex items-center text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors cursor-pointer"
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
          class="w-full justify-center text-sm font-semibold"
          :loading="loading"
          :disabled="!inputToken.trim()"
        >
          <ShieldCheck class="w-4 h-4" />
          <span>安全登录</span>
        </Button>
      </form>
    </div>
  </div>
</template>
