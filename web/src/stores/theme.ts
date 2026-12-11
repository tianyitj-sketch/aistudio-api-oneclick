import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

export type ThemePreference = 'light' | 'dark' | 'system'
export type AccentTheme = 'indigo' | 'emerald' | 'amber' | 'rose'

export interface AccentOption {
  id: AccentTheme
  label: string
  swatch: string
}

export const ACCENT_OPTIONS: AccentOption[] = [
  { id: 'indigo', label: '星云紫蓝', swatch: '#6366f1' },
  { id: 'emerald', label: '极光翠绿', swatch: '#10b981' },
  { id: 'amber', label: '流光琥珀', swatch: '#f59e0b' },
  { id: 'rose', label: '赛博玫瑰', swatch: '#f43f5e' },
]

const STORAGE_KEY = 'aistudio_theme'
const ACCENT_STORAGE_KEY = 'aistudio_accent'

function readStoredPreference(): ThemePreference {
  if (typeof window === 'undefined') return 'light'
  const raw = window.localStorage.getItem(STORAGE_KEY)
  if (raw === 'light' || raw === 'dark' || raw === 'system') return raw
  return 'light'
}

function readStoredAccent(): AccentTheme {
  if (typeof window === 'undefined') return 'indigo'
  const raw = window.localStorage.getItem(ACCENT_STORAGE_KEY)
  if (raw === 'indigo' || raw === 'emerald' || raw === 'amber' || raw === 'rose') {
    return raw
  }
  return 'indigo'
}

export const useThemeStore = defineStore('theme', () => {
  const preference = ref<ThemePreference>(readStoredPreference())
  const accent = ref<AccentTheme>(readStoredAccent())
  const systemDark = ref(
    typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-color-scheme: dark)').matches,
  )

  const isDark = computed(() =>
    preference.value === 'system' ? systemDark.value : preference.value === 'dark',
  )

  let mediaListenerAttached = false

  function applyDomTheme() {
    if (typeof document === 'undefined') return
    const dark = isDark.value
    const root = document.documentElement
    root.classList.toggle('dark', dark)
    root.dataset.theme = dark ? 'dark' : 'light'
    root.dataset.accent = accent.value
    root.style.colorScheme = dark ? 'dark' : 'light'
  }

  function setTheme(next: ThemePreference) {
    preference.value = next
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(STORAGE_KEY, next)
    }
    applyDomTheme()
  }

  function setAccent(next: AccentTheme) {
    accent.value = next
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(ACCENT_STORAGE_KEY, next)
    }
    applyDomTheme()
  }

  function toggleTheme() {
    setTheme(isDark.value ? 'light' : 'dark')
  }

  function initTheme() {
    if (typeof window !== 'undefined' && !mediaListenerAttached && window.matchMedia) {
      const mql = window.matchMedia('(prefers-color-scheme: dark)')
      systemDark.value = mql.matches
      mql.addEventListener('change', (e) => {
        systemDark.value = e.matches
        if (preference.value === 'system') {
          applyDomTheme()
        }
      })
      mediaListenerAttached = true
    }
    applyDomTheme()
  }

  return {
    preference,
    accent,
    isDark,
    setTheme,
    setAccent,
    toggleTheme,
    initTheme,
  }
})
