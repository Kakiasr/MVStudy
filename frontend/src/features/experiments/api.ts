export type ParamRule = {
  type: 'integer' | 'number' | 'string'
  minimum?: number
  maximum?: number
  default?: number | string
}
export type Algorithm = {
  algorithm_id: string
  algorithm_version: string
  name: string
  input_schema: {
    properties: { params: { properties: Record<string, ParamRule> } }
  }
  timeout_s: number
}
export type Run = {
  run_id: string
  status: 'queued' | 'running' | 'succeeded' | 'failed'
  outputs: { file_id: string; label: string }[]
  elapsed_ms: number | null
  error: { code: string; message: string } | null
}

const BASE = import.meta.env.VITE_API_URL || ''

// 01 号接入 JWT 后改为 Authorization；当前与后端 demo 一致用 X-Actor。
const ACTOR = { user_id: 'u1', role_id: 'student' }

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('X-Actor', JSON.stringify(ACTOR))
  const response = await fetch(`${BASE}${path}`, { ...init, headers })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.error?.message || `请求失败（${response.status}）`)
  return data as T
}

export function listAlgorithms(caseId = 'edge-case', version = 1): Promise<{ items: Algorithm[] }> {
  return request(`/api/algorithms?case_id=${caseId}&version=${version}`)
}

export function submitRun(body: {
  case_id: string
  version: number
  algorithm_id: string
  algorithm_version: string
  input_file_id: string
  params: Record<string, number | string>
}): Promise<{ run_id: string; status: string }> {
  return request('/api/runs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function getRun(runId: string): Promise<Run> {
  return request(`/api/runs/${runId}`)
}

// 01 号 F1 就绪后，产物下载改走 F1 授权地址。
export function outputUrl(runId: string, fileId: string): string {
  return `${BASE}/api/runs/${runId}/outputs/${fileId}`
}

// 本地样例：把选中的图片登记为 file_id。F1 就绪后改走 F1 上传。
export async function registerLocalImage(file: File): Promise<{ file_id: string }> {
  const form = new FormData()
  form.append('file', file)
  const response = await fetch(`${BASE}/api/experiments/local-files`, {
    method: 'POST',
    headers: { 'X-Actor': JSON.stringify(ACTOR) },
    body: form,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.error?.message || '图片登记失败')
  return data
}
