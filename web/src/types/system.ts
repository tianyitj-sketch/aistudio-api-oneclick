export interface SystemConfig {
  port: number
  signer_mode?: string
  signer_ready?: boolean
  signer_running?: boolean
  proxy_configured: boolean
  auth_enabled: boolean
  yaml_content: string
  log_level?: string
  dump_requests?: boolean
  debug_env_active?: boolean
  dump_to_file?: boolean
  dump_dir?: string
}
export interface UpdateLoggingConfigRequest {
  level?: string
  dump_requests?: boolean
  dump_to_file?: boolean
  dump_dir?: string
}
export interface UpdateLoggingConfigResponse {
  ok: boolean
  log_level: string
  dump_requests: boolean
  debug_env_active: boolean
  dump_to_file: boolean
  dump_dir: string
}

export interface HealthCheckResponse {
  status: string
}
export interface ApiKeyUsageCounters {
  requests: number
  success: number
  errors: number
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
}

export interface ApiKeyModelUsageItem {
  model: string
  requests: number
  total_tokens: number
}

export interface ApiKeyUsageSummary {
  today_date: string
  today: ApiKeyUsageCounters
  total: ApiKeyUsageCounters
  last_used_at?: number | null
  last_used_text?: string | null
  top_models?: ApiKeyModelUsageItem[]
}

export interface ApiKeyItem {
  name: string
  key: string
  created_at?: string | null
  usage?: ApiKeyUsageSummary | null
}

export interface CreateApiKeyRequest {
  name?: string
  key?: string
}

export interface UpdateApiKeyRequest {
  name: string
}
