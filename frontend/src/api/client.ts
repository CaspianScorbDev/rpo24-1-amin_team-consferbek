import type {
  CheckResult,
  CheckDepth,
  ComposeResult,
  DocumentDetail,
  DocumentList,
  EngineMode,
  NoteStyle,
  SaveDocumentPayload,
  ServiceStatus,
  StructureResult,
} from '@/types'

const BASE_URL = (import.meta.env.VITE_API_BASE as string | undefined) ?? '/api/v1'

export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

interface RequestOptions {
  method?: string
  body?: unknown
  signal?: AbortSignal
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, signal } = options
  let response: Response

  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      signal,
      headers: body === undefined ? { Accept: 'application/json' } : {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(
      'Не удалось связаться с сервером. Проверьте, что бэкенд запущен на порту 8000.',
      0,
    )
  }

  const text = await response.text()
  let payload: unknown = null
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = text
    }
  }

  if (!response.ok) {
    let message = `Ошибка ${response.status}`
    if (payload && typeof payload === 'object' && 'detail' in payload) {
      const detail = (payload as { detail: unknown }).detail
      if (typeof detail === 'string') {
        message = detail
      } else if (Array.isArray(detail)) {
        const parts = detail
          .map((item) => {
            if (item && typeof item === 'object' && 'msg' in item) {
              return String((item as { msg: unknown }).msg)
            }
            return ''
          })
          .filter(Boolean)
        if (parts.length) message = parts.join('; ')
      }
    } else if (typeof payload === 'string' && payload.trim()) {
      message = payload.slice(0, 300)
    }
    throw new ApiError(message, response.status)
  }

  return payload as T
}

export interface CheckPayload {
  text: string
  mode: EngineMode
  depth: CheckDepth
}

export interface StructurePayload {
  text: string
  mode: EngineMode
  title?: string
  style: NoteStyle
}

export const api = {
  status(signal?: AbortSignal): Promise<ServiceStatus> {
    return request<ServiceStatus>('/status', { signal })
  },

  check(payload: CheckPayload, signal?: AbortSignal): Promise<CheckResult> {
    return request<CheckResult>('/check', { method: 'POST', body: payload, signal })
  },

  structure(payload: StructurePayload, signal?: AbortSignal): Promise<StructureResult> {
    return request<StructureResult>('/structure', { method: 'POST', body: payload, signal })
  },

  compose(
    payload: CheckPayload & { title?: string; style: NoteStyle },
    signal?: AbortSignal,
  ): Promise<ComposeResult> {
    return request<ComposeResult>('/compose', { method: 'POST', body: payload, signal })
  },

  listDocuments(limit = 100, offset = 0, signal?: AbortSignal): Promise<DocumentList> {
    return request<DocumentList>(`/documents?limit=${limit}&offset=${offset}`, { signal })
  },

  getDocument(id: number, signal?: AbortSignal): Promise<DocumentDetail> {
    return request<DocumentDetail>(`/documents/${id}`, { signal })
  },

  saveDocument(payload: SaveDocumentPayload, signal?: AbortSignal): Promise<DocumentDetail> {
    return request<DocumentDetail>('/documents', { method: 'POST', body: payload, signal })
  },

  deleteDocument(id: number, signal?: AbortSignal): Promise<void> {
    return request<void>(`/documents/${id}`, { method: 'DELETE', signal })
  },
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message
  if (error instanceof Error) return error.message
  return 'Произошла неизвестная ошибка'
}
