import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { AI_GIRL_THEMES, type AiGirlTheme } from '@/themes/aiGirls.ts'

export type ThemePreference = 'auto' | 'light' | 'dark'
export type WatermarkMode = 'clear' | 'soft' | 'off'

const STORAGE_KEY = 'aistudio_theme'
const GIRL_KEY = 'aistudio_girl_id'
const WATERMARK_KEY = 'aistudio_watermark_mode'

function isNightByClock(date: Date = new Date()): boolean {
  const hour = date.getHours()
  return hour >= 19 || hour < 7
}

function readStoredPreference(): ThemePreference {
  if (typeof window === 'undefined') return 'light'
  const raw = window.localStorage.getItem(STORAGE_KEY)
  if (raw === 'auto' || raw === 'light' || raw === 'dark') return raw
  return 'light'
}

function readStoredGirlId(): string {
  if (typeof window === 'undefined') return 'claude'
  const raw = window.localStorage.getItem(GIRL_KEY)
  if (raw && AI_GIRL_THEMES.some((g) => g.id === raw)) return raw
  return 'claude'
}

function readStoredWatermark(): WatermarkMode {
  if (typeof window === 'undefined') return 'clear'
  const raw = window.localStorage.getItem(WATERMARK_KEY)
  if (raw === 'clear' || raw === 'soft' || raw === 'off') return raw
  return 'clear'
}

export const useThemeStore = defineStore('theme', () => {
  const preference = ref<ThemePreference>(readStoredPreference())
  const girlId = ref<string>(readStoredGirlId())
  const watermarkMode = ref<WatermarkMode>(readStoredWatermark())
  const clockNight = ref<boolean>(isNightByClock())

  const activeGirl = computed<AiGirlTheme>(
    () => AI_GIRL_THEMES.find((g) => g.id === girlId.value) || AI_GIRL_THEMES[0],
  )

  const isDark = computed(() => activeGirl.value.isDark)

  let clockTimer: ReturnType<typeof setInterval> | null = null

  function applyDomTheme() {
    if (typeof document === 'undefined') return
    const girl = activeGirl.value
    const dark = girl.isDark
    const root = document.documentElement
    root.classList.toggle('dark', dark)
    root.dataset.theme = dark ? 'dark' : 'light'
    root.dataset.girl = girl.id
    root.style.colorScheme = dark ? 'dark' : 'light'
    for (const [k, v] of Object.entries(girl.vars)) {
      root.style.setProperty(k, v)
    }
  }

  function setGirl(id: string) {
    const found = AI_GIRL_THEMES.find((g) => g.id === id)
    if (!found) return
    girlId.value = found.id
    preference.value = found.isDark ? 'dark' : 'light'
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(GIRL_KEY, found.id)
      window.localStorage.setItem(STORAGE_KEY, preference.value)
    }
    applyDomTheme()
  }

  function nextGirl() {
    const idx = AI_GIRL_THEMES.findIndex((g) => g.id === girlId.value)
    const next = AI_GIRL_THEMES[(idx + 1) % AI_GIRL_THEMES.length]
    setGirl(next.id)
  }

  function setTheme(next: ThemePreference) {
    preference.value = next
    clockNight.value = isNightByClock()
    const wantDark = next === 'auto' ? clockNight.value : next === 'dark'
    if (activeGirl.value.isDark !== wantDark) {
      girlId.value = wantDark ? 'grok' : 'claude'
    }
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(STORAGE_KEY, next)
      window.localStorage.setItem(GIRL_KEY, girlId.value)
    }
    applyDomTheme()
  }

  function toggleTheme() {
    setTheme(isDark.value ? 'light' : 'dark')
  }

  function setWatermarkMode(mode: WatermarkMode) {
    watermarkMode.value = mode
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(WATERMARK_KEY, mode)
    }
  }

  function cycleWatermark() {
    const order: WatermarkMode[] = ['clear', 'soft', 'off']
    const next = order[(order.indexOf(watermarkMode.value) + 1) % order.length]
    setWatermarkMode(next)
  }

  function initTheme() {
    clockNight.value = isNightByClock()
    if (preference.value === 'auto') {
      const wantDark = clockNight.value
      if (activeGirl.value.isDark !== wantDark) {
        girlId.value = wantDark ? 'grok' : 'claude'
      }
    }
    applyDomTheme()
    if (typeof window !== 'undefined' && clockTimer === null) {
      clockTimer = setInterval(() => {
        const nextNight = isNightByClock()
        if (nextNight !== clockNight.value) {
          clockNight.value = nextNight
          if (preference.value === 'auto') {
            girlId.value = nextNight ? 'grok' : 'claude'
            applyDomTheme()
          }
        }
      }, 60_000)
    }
  }

  return {
    preference,
    girlId,
    activeGirl,
    isDark,
    watermarkMode,
    setGirl,
    nextGirl,
    setTheme,
    toggleTheme,
    setWatermarkMode,
    cycleWatermark,
    initTheme,
  }
})
