<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { poolApi } from '@/api/pool.ts'
import { useClipboard } from '@/composables/useClipboard.ts'
import type { NetworkInfoResponse } from '@/types/pool.ts'
import {
  Check,
  Copy,
  Globe,
  Network,
  ShieldAlert,
  ShieldCheck,
  Wifi,
} from 'lucide-vue-next'

const { copied, copy } = useClipboard()
const netInfo = ref<NetworkInfoResponse | null>(null)
const activeMode = ref<'lan' | 'public' | 'domain'>('lan')
const customPublicHost = ref('')
const customDomain = ref('api.example.com')

const isDocker = computed(() => Boolean(netInfo.value?.is_docker))
const port = computed(() => netInfo.value?.port || 8080)

const browserOrigin = computed(() => {
  if (typeof window !== 'undefined' && window.location?.origin) {
    return window.location.origin.replace(/\/+$/, '')
  }
  return (netInfo.value?.current_origin || `http://127.0.0.1:${port.value}`).replace(/\/+$/, '')
})

const browserHost = computed(() => {
  if (typeof window !== 'undefined' && window.location?.hostname) {
    return window.location.hostname
  }
  return ''
})

function isPrivateOrLocalHost(host: string): boolean {
  if (!host) return true
  if (host === 'localhost' || host === '127.0.0.1' || host === '::1') return true
  return (
    host.startsWith('192.168.') ||
    host.startsWith('10.') ||
    /^172\.(1[6-9]|2\d|3[0-1])\./.test(host)
  )
}

const selectedLanBase = computed(() => {
  const host = browserHost.value
  // Docker / 反向代理 / 端口映射场景下，当前浏览器地址就是最准确的宿主机 IP + 映射端口
  if (host && host !== 'localhost' && host !== '127.0.0.1') {
    if (isDocker.value || isPrivateOrLocalHost(host)) {
      return browserOrigin.value
    }
  }
  const ip = netInfo.value?.primary_lan_ip || '192.168.1.100'
  return `http://${ip}:${port.value}`
})

const displayLanCandidates = computed(() => {
  const list: string[] = []
  const seen = new Set<string>()
  const add = (url: string) => {
    const clean = url.replace(/\/+$/, '')
    if (!clean || seen.has(clean)) return
    seen.add(clean)
    list.push(clean)
  }
  if (browserHost.value && browserHost.value !== 'localhost' && browserHost.value !== '127.0.0.1') {
    add(browserOrigin.value)
  }
  if (!isDocker.value && netInfo.value?.lan_ips?.length) {
    for (const ip of netInfo.value.lan_ips) {
      add(`http://${ip}:${port.value}`)
    }
  }
  return list
})

const publicBase = computed(() => {
  const raw = customPublicHost.value.trim()
  if (!raw) {
    if (netInfo.value?.public_url) return netInfo.value.public_url.replace(/\/+$/, '')
    if (browserHost.value && !isPrivateOrLocalHost(browserHost.value)) {
      return browserOrigin.value
    }
    return `http://你的公网IP:${port.value}`
  }
  if (/^https?:\/\//i.test(raw)) return raw.replace(/\/+$/, '')
  return raw.includes(':') ? `http://${raw}` : `http://${raw}:${port.value}`
})

const domainBase = computed(() => {
  const raw = customDomain.value.trim() || 'api.example.com'
  if (/^https?:\/\//i.test(raw)) return raw.replace(/\/+$/, '')
  return `https://${raw.replace(/\/+$/, '')}`
})

const activeBaseUrl = computed(() => {
  if (activeMode.value === 'lan') return selectedLanBase.value
  if (activeMode.value === 'public') return publicBase.value
  return domainBase.value
})

const upstreamProxyTarget = computed(() => {
  if (
    isDocker.value &&
    browserHost.value &&
    isPrivateOrLocalHost(browserHost.value) &&
    browserHost.value !== 'localhost' &&
    browserHost.value !== '127.0.0.1'
  ) {
    return browserOrigin.value
  }
  return `http://127.0.0.1:${port.value}`
})

const nginxSnippet = computed(() => `server {
    listen 443 ssl http2;
    server_name ${customDomain.value.trim() || 'api.example.com'};

    ssl_certificate     /path/to/fullchain.pem;
    ssl_certificate_key /path/to/privkey.pem;

    # 反代网关（关键：关闭缓冲，确保 SSE 流式输出不卡顿）
    location / {
        proxy_pass ${upstreamProxyTarget.value};
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        proxy_cache off;
        chunked_transfer_encoding on;
        proxy_read_timeout 300s;
    }
}`)

const caddySnippet = computed(() => `${customDomain.value.trim() || 'api.example.com'} {
    reverse_proxy ${upstreamProxyTarget.value.replace(/^https?:\/\//, '')} {
        flush_interval -1
    }
}`)

const cloudflaredSnippet = computed(() => `# 无需公网 IP：将内网服务暴露到临时或固定 Cloudflare Tunnel
cloudflared tunnel --url ${upstreamProxyTarget.value}`)

const curlSnippet = computed(() => `curl ${activeBaseUrl.value}/v1/chat/completions \\
  -H "Authorization: Bearer 你的API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"model":"gemini-3.8-flash","messages":[{"role":"user","content":"你好"}],"stream":false}'`)

async function loadNetwork() {
  try {
    netInfo.value = await poolApi.networkInfo()
    if (!customPublicHost.value) {
      if (netInfo.value?.public_url) {
        customPublicHost.value = netInfo.value.public_url
      } else if (browserHost.value && !isPrivateOrLocalHost(browserHost.value)) {
        customPublicHost.value = browserOrigin.value
      }
    }
  } catch {
    // 忽略失败
  }
}

function handleCopy(text: string, key: string) {
  void copy(text, key, '已复制到剪贴板')
}

onMounted(() => {
  void loadNetwork()
})
</script>

<template>
  <div class="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-2xs space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2">
        <Network class="w-4 h-4 text-brand-600" />
        <h3 class="text-sm font-semibold text-slate-900">局域网 / 公网 / 域名调用接入指南</h3>
      </div>
      <div v-if="netInfo" class="flex flex-wrap items-center gap-2 text-[11px]">
        <span
          class="inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-medium"
          :class="netInfo.api_key_configured
            ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
            : 'border-amber-200 bg-amber-50 text-amber-800'"
        >
          <ShieldCheck v-if="netInfo.api_key_configured" class="w-3 h-3" />
          <ShieldAlert v-else class="w-3 h-3" />
          {{ netInfo.api_key_configured ? `API Key 已启用 (${netInfo.api_key_count})` : '未设 API Key（公网切勿免密开放）' }}
        </span>
        <span
          class="inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-medium"
          :class="netInfo.web_password_configured
            ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
            : 'border-amber-200 bg-amber-50 text-amber-800'"
        >
          <ShieldCheck v-if="netInfo.web_password_configured" class="w-3 h-3" />
          <ShieldAlert v-else class="w-3 h-3" />
          {{ netInfo.web_password_configured ? 'Web 管理密码已启用' : '未设 AISTUDIO_WEB_PASSWORD' }}
        </span>
      </div>
    </div>

    <!-- 场景切换 -->
    <div class="flex flex-wrap items-center gap-1.5">
      <button
        type="button"
        class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer"
        :class="activeMode === 'lan' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200/70'"
        @click="activeMode = 'lan'"
      >
        <Wifi class="w-3.5 h-3.5" />
        <span>局域网调用</span>
      </button>
      <button
        type="button"
        class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer"
        :class="activeMode === 'public' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200/70'"
        @click="activeMode = 'public'"
      >
        <Network class="w-3.5 h-3.5" />
        <span>公网 IP 调用</span>
      </button>
      <button
        type="button"
        class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer"
        :class="activeMode === 'domain' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200/70'"
        @click="activeMode = 'domain'"
      >
        <Globe class="w-3.5 h-3.5" />
        <span>域名 HTTPS 调用</span>
      </button>
    </div>

    <!-- 局域网 -->
    <div v-if="activeMode === 'lan'" class="space-y-3 text-xs">
      <div class="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 space-y-2">
        <div class="text-slate-700 font-medium">
          <template v-if="isDocker">
            当前运行在 <code class="font-mono bg-white px-1.5 py-0.5 rounded border border-slate-200">Docker / NAS</code> 模式（容器内端口 {{ port }}），已自动识别当前浏览器访问的实际宿主机地址与映射端口：
          </template>
          <template v-else>
            网关默认监听 <code class="font-mono bg-white px-1.5 py-0.5 rounded border border-slate-200">0.0.0.0:{{ port }}</code>，同一 Wi-Fi / 局域网下的手机、平板或另一台电脑可直接访问：
          </template>
        </div>
        <div v-if="displayLanCandidates.length" class="flex flex-wrap gap-2">
          <button
            v-for="base in displayLanCandidates"
            :key="base"
            type="button"
            class="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1 font-mono text-slate-800 hover:border-brand-300 cursor-pointer"
            @click="handleCopy(`${base}/v1`, `lan-${base}`)"
          >
            <span>{{ base }}/v1</span>
            <Check v-if="copied === `lan-${base}`" class="w-3 h-3 text-emerald-600" />
            <Copy v-else class="w-3 h-3 text-slate-400" />
          </button>
        </div>
        <div v-else class="text-slate-400">未检测到局域网 IPv4，请直接用你打开本面板的「宿主机 IP:映射端口」作为接入地址。</div>
      </div>

      <div v-if="netInfo?.firewall_cmd_ps" class="rounded-xl border border-slate-200 bg-slate-900 text-slate-100 p-3 space-y-1.5">
        <div class="flex items-center justify-between text-[11px] text-slate-400">
          <span>若同局域网设备连不上，请以「管理员 PowerShell」放行专网入站端口 {{ port }}：</span>
          <button
            type="button"
            class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 cursor-pointer"
            @click="handleCopy(netInfo.firewall_cmd_ps, 'fw')"
          >
            <Check v-if="copied === 'fw'" class="w-3 h-3 text-emerald-400" />
            <Copy v-else class="w-3 h-3" />
            <span>复制</span>
          </button>
        </div>
        <pre class="font-mono text-[11px] overflow-x-auto text-emerald-300"><code>{{ netInfo.firewall_cmd_ps }}</code></pre>
      </div>
    </div>

    <!-- 公网 IP -->
    <div v-else-if="activeMode === 'public'" class="space-y-3 text-xs">
      <div class="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 space-y-1.5 text-amber-900">
        <div class="font-semibold">公网暴露前必做安全检查</div>
        <ul class="list-disc list-inside space-y-1 text-[11px]">
          <li>先在上方「API 密钥管理」添加至少 1 个 <code class="font-mono">api_keys</code>，否则公网任何人都能直接调用你的额度。</li>
          <li>在启动环境设置环境变量 <code class="font-mono">AISTUDIO_WEB_PASSWORD=你的强密码</code> 后重启网关，防止管理控制台和 Cookie 被外部访问。</li>
          <li>家庭宽带在路由器做「端口映射（外部端口 → 本机 {{ selectedLanBase.replace('http://', '') }}）」；云服务器在安全组放行 TCP {{ port }}。</li>
        </ul>
      </div>

      <div class="flex items-center gap-2">
        <span class="text-slate-600 shrink-0">输入公网 IP（可选端口）：</span>
        <input
          v-model="customPublicHost"
          type="text"
          placeholder="例如 123.45.67.89 或 123.45.67.89:18080"
          class="flex-1 rounded-lg border border-slate-200 px-3 py-1.5 font-mono text-xs"
        >
      </div>
    </div>

    <!-- 域名 HTTPS -->
    <div v-else class="space-y-3 text-xs">
      <div class="flex items-center gap-2">
        <span class="text-slate-600 shrink-0">输入你的域名：</span>
        <input
          v-model="customDomain"
          type="text"
          placeholder="例如 api.example.com"
          class="flex-1 rounded-lg border border-slate-200 px-3 py-1.5 font-mono text-xs"
        >
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-3">
        <div class="rounded-xl border border-slate-800 bg-slate-900 text-slate-100 p-3 space-y-1.5">
          <div class="flex items-center justify-between text-[11px] text-slate-400">
            <span>Nginx 反向代理配置（已关闭缓冲保流式）</span>
            <button
              type="button"
              class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 cursor-pointer"
              @click="handleCopy(nginxSnippet, 'nginx')"
            >
              <Check v-if="copied === 'nginx'" class="w-3 h-3 text-emerald-400" />
              <Copy v-else class="w-3 h-3" />
              <span>复制</span>
            </button>
          </div>
          <pre class="font-mono text-[11px] overflow-x-auto text-slate-200 leading-relaxed"><code>{{ nginxSnippet }}</code></pre>
        </div>

        <div class="space-y-3">
          <div class="rounded-xl border border-slate-800 bg-slate-900 text-slate-100 p-3 space-y-1.5">
            <div class="flex items-center justify-between text-[11px] text-slate-400">
              <span>Caddyfile（全自动 HTTPS 证书）</span>
              <button
                type="button"
                class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 cursor-pointer"
                @click="handleCopy(caddySnippet, 'caddy')"
              >
                <Check v-if="copied === 'caddy'" class="w-3 h-3 text-emerald-400" />
                <Copy v-else class="w-3 h-3" />
                <span>复制</span>
              </button>
            </div>
            <pre class="font-mono text-[11px] overflow-x-auto text-slate-200"><code>{{ caddySnippet }}</code></pre>
          </div>

          <div class="rounded-xl border border-slate-800 bg-slate-900 text-slate-100 p-3 space-y-1.5">
            <div class="flex items-center justify-between text-[11px] text-slate-400">
              <span>Cloudflare Tunnel（无公网 IP 也能域名调用）</span>
              <button
                type="button"
                class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 cursor-pointer"
                @click="handleCopy(cloudflaredSnippet, 'cf')"
              >
                <Check v-if="copied === 'cf'" class="w-3 h-3 text-emerald-400" />
                <Copy v-else class="w-3 h-3" />
                <span>复制</span>
              </button>
            </div>
            <pre class="font-mono text-[11px] overflow-x-auto text-emerald-300"><code>{{ cloudflaredSnippet }}</code></pre>
          </div>
        </div>
      </div>
    </div>

    <!-- 当前模式对应接口地址与 cURL 测通 -->
    <div class="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 space-y-2 text-xs">
      <div class="grid grid-cols-1 md:grid-cols-2 gap-2">
        <div class="flex items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2">
          <div class="min-w-0">
            <div class="text-[11px] text-slate-400">OpenAI 兼容接口（Cherry Studio / SillyTavern / NextChat）</div>
            <div class="font-mono text-slate-800 truncate">{{ activeBaseUrl }}/v1</div>
          </div>
          <button
            type="button"
            class="shrink-0 p-1.5 rounded hover:bg-slate-100 text-slate-500 cursor-pointer"
            @click="handleCopy(`${activeBaseUrl}/v1`, 'oa-url')"
          >
            <Check v-if="copied === 'oa-url'" class="w-3.5 h-3.5 text-emerald-600" />
            <Copy v-else class="w-3.5 h-3.5" />
          </button>
        </div>

        <div class="flex items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2">
          <div class="min-w-0">
            <div class="text-[11px] text-slate-400">Google Gemini 原生地址（Base URL，勿重复加 /v1beta）</div>
            <div class="font-mono text-slate-800 truncate">{{ activeBaseUrl }}</div>
          </div>
          <button
            type="button"
            class="shrink-0 p-1.5 rounded hover:bg-slate-100 text-slate-500 cursor-pointer"
            @click="handleCopy(activeBaseUrl, 'gm-url')"
          >
            <Check v-if="copied === 'gm-url'" class="w-3.5 h-3.5 text-emerald-600" />
            <Copy v-else class="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div class="rounded-lg border border-slate-800 bg-slate-900 text-slate-100 p-2.5">
        <div class="flex items-center justify-between text-[11px] text-slate-400 mb-1">
          <span>对应 cURL 测试命令</span>
          <button
            type="button"
            class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 cursor-pointer"
            @click="handleCopy(curlSnippet, 'curl-demo')"
          >
            <Check v-if="copied === 'curl-demo'" class="w-3 h-3 text-emerald-400" />
            <Copy v-else class="w-3 h-3" />
            <span>复制</span>
          </button>
        </div>
        <pre class="font-mono text-[11px] overflow-x-auto text-slate-200"><code>{{ curlSnippet }}</code></pre>
      </div>
    </div>
  </div>
</template>
