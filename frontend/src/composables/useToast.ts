import { reactive } from 'vue'

export type ToastType = 'success' | 'error' | 'info'

export interface Toast {
  id: number
  type: ToastType
  title: string
  message?: string
}

const toasts = reactive<Toast[]>([])
let counter = 0

function push(type: ToastType, title: string, message?: string): number {
  const id = ++counter
  toasts.push({ id, type, title, message })
  const timeout = type === 'error' ? 7000 : 4200
  window.setTimeout(() => remove(id), timeout)
  return id
}

function remove(id: number): void {
  const index = toasts.findIndex((toast) => toast.id === id)
  if (index !== -1) toasts.splice(index, 1)
}

export function useToast() {
  return {
    toasts,
    remove,
    success: (title: string, message?: string) => push('success', title, message),
    error: (title: string, message?: string) => push('error', title, message),
    info: (title: string, message?: string) => push('info', title, message),
  }
}
