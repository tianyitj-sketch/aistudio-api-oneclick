import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

export type ThemePreference = 'auto' | 'light' | 'dark'

const STORAGE_KEY = 'aistudio_theme'

/** 07:00 ~ 18:59 为白天（方案 B 冰川渐变），19:00 ~ 次日 06:59 为夜晚（方案 A 深空赛博） */
function isNightByClock(date: Date = new Date()): boolean {
  const hour = date.getHours()
  return hour >= 19 || hour < 7
}

function readStoredPreference(): ThemePreference {
  if (typeof window === 'undefined') return 'auto'
  const raw = window.localStorage.getItem(STORAGE_KEY)
  if (raw === 'auto' || raw === 'light' || raw === 'dark') return raw
  if (raw === 'system') return 'auto'
  return 'auto'
}

export const useThemeStore = defineStore('theme', () => {
  const preference = ref<ThemePreference>(readStoredPreference())
  const clockNight = ref<boolean>(isNightByClock())

  const isDark = computed(() =>
    preference.value === 'auto' ? clockNight.value : preference.value === 'dark',
  )

  let clockTimer: ReturnType<typeof setInterval> | null = null

  function applyDomTheme() {
    if (typeof document === 'undefined') return
    const dark = isDark.value
    const root = document.documentElement
    root.classList.toggle('dark', dark)
    root.dataset.theme = dark ? 'dark' : 'light'
    root.style.colorScheme = dark ? 'dark' : 'light'
  }

  function setTheme(next: ThemePreference) {
    preference.value = next
    clockNight.value = isNightByClock()
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(STORAGE_KEY, next)
    }
    applyDomTheme()
  }

  function toggleTheme() {
    if (preference.value === 'auto') {
      setTheme(isDark.value ? 'light' : 'dark')
    } else if (preference.value === 'light') {
      setTheme('dark')
    } else {
      setTheme('auto')
    }
  }

  function initTheme() {
    clockNight.value = isNightByClock()
    applyDomTheme()
    if (typeof window !== 'undefined' && clockTimer === null) {
      clockTimer = setInterval(() => {
        const nextNight = isNightByClock()
        if (nextNight !== clockNight.value) {
          clockNight.value = nextNight
          if (preference.value === 'auto') {
            applyDomTheme()
          }
        }
      }, 60_000)
    }
  }

  return {
    preference,
    isDark,
    setTheme,
    toggleTheme,
    initTheme,
  }
})
