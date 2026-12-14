import { request } from './client.ts'
import type {
  ActivitySnapshot,
  BackendLogsResponse,
  BrowsersOverviewResponse,
  CookieKeepalive,
  EnhancementsConfig,
  ErrorListResponse,
  ExtensionSyncStatus,
  KeyUsageSnapshotResponse,
  LiveModelsResponse,
  MihomoConfigResponse,
  MihomoProxiesResponse,
  ModelCatalogConfig,
  ModelQuotasResponse,
  NetworkInfoResponse,
  PoolAccountRow,
  PoolBulkResult,
  PoolEnhancementsResponse,
  PoolImportResult,
  PoolOverview,
  PreferFreeMode,
  PreferFreePolicyResponse,
  QuotaResetInfo,
  QuotaResetUpdate,
} from '@/types/pool.ts'

export const poolApi = {
  overview(): Promise<PoolOverview> {
    return request<PoolOverview>('/pool/overview')
  },

  accounts(): Promise<Record<string, PoolAccountRow>> {
    return request<Record<string, PoolAccountRow>>('/rotation/accounts')
  },

  quotaReset(): Promise<QuotaResetInfo> {
    return request<QuotaResetInfo>('/pool/quota-reset')
  },

  updateQuotaReset(payload: QuotaResetUpdate): Promise<QuotaResetInfo & { ok: boolean }> {
    return request<QuotaResetInfo & { ok: boolean }>('/pool/quota-reset', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  preferFreePolicy(): Promise<PreferFreePolicyResponse> {
    return request<PreferFreePolicyResponse>('/pool/prefer-free')
  },

  updatePreferFreePolicy(payload: {
    prefer_free_mode?: PreferFreeMode
    prefer_free_models?: string[]
    remember_paid_account?: boolean
  }): Promise<PreferFreePolicyResponse> {
    return request<PreferFreePolicyResponse>('/pool/prefer-free', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  importMulti(content: string, namePrefix = 'Google Account', group = 'default'): Promise<PoolImportResult> {
    return request<PoolImportResult>('/pool/import', {
      method: 'POST',
      body: JSON.stringify({ content, name_prefix: namePrefix, group }),
    })
  },

  bulk(action: 'enable' | 'disable' | 'delete' | 'clear_cooldown', accountIds: string[], model?: string): Promise<PoolBulkResult> {
    return request<PoolBulkResult>('/pool/bulk', {
      method: 'POST',
      body: JSON.stringify({ action, account_ids: accountIds, model }),
    })
  },

  enhancements(): Promise<PoolEnhancementsResponse> {
    return request<PoolEnhancementsResponse>('/pool/enhancements')
  },

  updateEnhancements(payload: Partial<EnhancementsConfig>): Promise<{ ok: boolean; enhancements: EnhancementsConfig }> {
    return request<{ ok: boolean; enhancements: EnhancementsConfig }>('/pool/enhancements', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  errors(limit = 100): Promise<ErrorListResponse> {
    return request<ErrorListResponse>(`/pool/errors?limit=${limit}`)
  },

  activity(limit = 100): Promise<ActivitySnapshot> {
    return request<ActivitySnapshot>(`/pool/activity?limit=${limit}`)
  },

  clearActivity(): Promise<{ ok: boolean; cleared: number }> {
    return request<{ ok: boolean; cleared: number }>('/pool/activity', { method: 'DELETE' })
  },

  /** Cookie 保活状态与手动续期 */
  cookieStatus(): Promise<CookieKeepalive> {
    return request<CookieKeepalive>('/pool/cookies')
  },

  extensionStatus(): Promise<ExtensionSyncStatus> {
    return request<ExtensionSyncStatus>('/pool/extension/status')
  },

  browsersOverview(): Promise<BrowsersOverviewResponse> {
    return request<BrowsersOverviewResponse>('/pool/extension/browsers')
  },

  updateBrowserSetting(payload: {
    profile_key: string
    auto_launch?: boolean
    display_name?: string
  }): Promise<{ ok: boolean }> {
    return request<{ ok: boolean }>('/pool/extension/browsers/settings', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  launchBrowsers(profileKey?: string): Promise<{ ok: boolean; error?: string }> {
    return request<{ ok: boolean; error?: string }>('/pool/extension/browsers/launch', {
      method: 'POST',
      body: JSON.stringify(profileKey ? { profile_key: profileKey } : {}),
    })
  },

  triggerExtensionSync(payload: {
    account_id?: string
    instance_id?: string
    force_tab?: boolean
    open_browser?: boolean
    mode?: 'update_only' | 'import_all'
    name_prefix?: string
    group?: string
    reason?: string
  }): Promise<{
    ok: boolean
    imported_count?: number
    updated_count?: number
    needs_login?: boolean
    message?: string
    error?: string
  }> {
    return request('/pool/extension/trigger', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  updateCookieConfig(payload: {
    enabled?: boolean
    interval_minutes?: number
    refresh_on_expired?: boolean
    browser_mode?: 'hidden' | 'headless' | 'off'
    browser_interval_minutes?: number
    extension_interval_minutes?: number
    allow_python_direct_rotate?: boolean
  }): Promise<{ ok: boolean; config: CookieKeepalive['config'] }> {
    return request<{ ok: boolean; config: CookieKeepalive['config'] }>('/pool/cookies', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  /** 打开真浏览器窗口登录一次，成功后自动抓取新 Cookie */
  browserLogin(accountId: string): Promise<{ started: boolean; error?: string }> {
    return request<{ started: boolean; error?: string }>(
      `/accounts/${encodeURIComponent(accountId)}/browser-login`,
      { method: 'POST' },
    )
  },

  browserLoginStatus(accountId: string): Promise<{
    running: boolean
    ok?: boolean
    needs_login?: boolean
    url?: string
    count?: number
    error?: string
    has_profile?: boolean
  }> {
    return request(`/accounts/${encodeURIComponent(accountId)}/browser-status`)
  },

  /** 无头浏览器打开 AI Studio，让 Google 重新下发 Cookie */
  browserRefresh(accountId: string): Promise<{
    ok: boolean
    needs_login: boolean
    changed?: number
    changed_names?: string[]
    error?: string
    url?: string
  }> {
    return request(`/accounts/${encodeURIComponent(accountId)}/browser-refresh`, {
      method: 'POST',
    })
  },

  refreshCookies(accountIds?: string[]): Promise<{ ok: boolean }> {
    return request<{ ok: boolean }>('/pool/cookies/refresh', {
      method: 'POST',
      body: JSON.stringify(accountIds && accountIds.length ? accountIds : null),
    })
  },

  liveModels(probe = false): Promise<LiveModelsResponse> {
    return request<LiveModelsResponse>(`/pool/models/live?probe=${probe ? 'true' : 'false'}`, {
      method: 'POST',
    })
  },

  clearErrors(): Promise<{ ok: boolean; cleared: number }> {
    return request<{ ok: boolean; cleared: number }>('/pool/errors', { method: 'DELETE' })
  },

  modelQuotas(chatOnly = true): Promise<ModelQuotasResponse> {
    return request<ModelQuotasResponse>(`/pool/model-quotas?chat_only=${chatOnly ? 'true' : 'false'}`)
  },

  updateModelCatalog(
    payload: Partial<ModelCatalogConfig>,
  ): Promise<{ ok: boolean; model_catalog: ModelCatalogConfig }> {
    return request<{ ok: boolean; model_catalog: ModelCatalogConfig }>('/pool/model-catalog', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  logs(limit = 200, level?: string): Promise<BackendLogsResponse> {
    const qs = new URLSearchParams({ limit: String(limit) })
    if (level && level !== 'ALL') qs.set('level', level)
    return request<BackendLogsResponse>(`/pool/logs?${qs.toString()}`)
  },

  clearLogs(): Promise<{ ok: boolean; cleared: number }> {
    return request<{ ok: boolean; cleared: number }>('/pool/logs', { method: 'DELETE' })
  },

  /** 用户确认已完成 Google 身份验证：清除标记并重新启用账号 */
  markAccountVerified(accountId: string): Promise<{ id: string; enabled: boolean; needs_verification: boolean }> {
    return request<{ id: string; enabled: boolean; needs_verification: boolean }>(
      `/accounts/${encodeURIComponent(accountId)}/verify`,
      { method: 'POST' },
    )
  },

  networkInfo(): Promise<NetworkInfoResponse> {
    return request<NetworkInfoResponse>('/pool/network-info')
  },

  keyUsage(): Promise<KeyUsageSnapshotResponse> {
    return request<KeyUsageSnapshotResponse>('/pool/key-usage')
  },

  resetKeyUsage(key?: string): Promise<{ ok: boolean; cleared: number }> {
    return request<{ ok: boolean; cleared: number }>('/pool/key-usage/reset', {
      method: 'POST',
      body: JSON.stringify({ key: key || null }),
    })
  },

  mihomoConfig(): Promise<MihomoConfigResponse> {
    return request<MihomoConfigResponse>('/pool/mihomo/config')
  },

  saveMihomoConfig(payload: {
    api_url: string
    secret?: string
    clear_secret?: boolean
    test_url?: string
  }): Promise<MihomoConfigResponse & { ok: boolean }> {
    return request<MihomoConfigResponse & { ok: boolean }>('/pool/mihomo/config', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  mihomoProxies(): Promise<MihomoProxiesResponse> {
    return request<MihomoProxiesResponse>('/pool/mihomo/proxies')
  },

  mihomoSelect(group: string, node: string): Promise<{ ok: boolean; group: string; now: string }> {
    return request<{ ok: boolean; group: string; now: string }>('/pool/mihomo/select', {
      method: 'PUT',
      body: JSON.stringify({ group, node }),
    })
  },

  mihomoDelay(payload: {
    group?: string
    node?: string
    timeout_ms?: number
  }): Promise<{ ok: boolean; scope: string; delay?: number | null; delays?: Record<string, number>; error?: string }> {
    return request('/pool/mihomo/delay', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
}
