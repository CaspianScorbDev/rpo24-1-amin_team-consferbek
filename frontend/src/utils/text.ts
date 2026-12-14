import type { Edit } from '@/types'

export function applyEdits(original: string, edits: Edit[], accepted: Set<number>): string {
  const chosen = edits.filter((edit) => accepted.has(edit.id)).sort((a, b) => a.start - b.start)
  // API считает позиции по символам Unicode, а String.slice использует UTF-16.
  const chars = Array.from(original)
  const parts: string[] = []
  let cursor = 0

  for (const edit of chosen) {
    if (edit.start < cursor) continue
    parts.push(chars.slice(cursor, edit.start).join(''))
    parts.push(edit.replacement)
    cursor = edit.end
  }
  parts.push(chars.slice(cursor).join(''))
  return parts.join('')
}

export function visibleToken(value: string): string {
  return value
    .replace(/ /g, '·')
    .replace(/\t/g, '→')
    .replace(/\n/g, '↵')
}

export function countWords(text: string): number {
  const matches = text.trim().match(/[А-Яа-яЁёA-Za-z0-9]+/g)
  return matches ? matches.length : 0
}

export function pluralRu(count: number, forms: [string, string, string]): string {
  const abs = Math.abs(count) % 100
  const last = abs % 10
  if (abs > 10 && abs < 20) return forms[2]
  if (last > 1 && last < 5) return forms[1]
  if (last === 1) return forms[0]
  return forms[2]
}

export function formatElapsed(ms: number): string {
  if (ms < 1000) return `${ms} мс`
  if (ms < 60_000) return `${(ms / 1000).toFixed(1).replace('.', ',')} с`
  const minutes = Math.floor(ms / 60_000)
  const seconds = Math.round((ms % 60_000) / 1000)
  return `${minutes} мин ${seconds} с`
}

export function formatDate(iso: string): string {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return iso
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
    .format(date)
    .replace(' г.', '')
}

export function truncate(text: string, length = 160): string {
  const clean = text.replace(/\s+/g, ' ').trim()
  if (clean.length <= length) return clean
  return `${clean.slice(0, length - 1).trimEnd()}…`
}

export function safeFilename(title: string, extension: string): string {
  const cleaned = title
    .toLowerCase()
    .replace(/[\\/:*?"<>|]/g, '')
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 80)
  return `${cleaned || 'consferbek'}.${extension}`
}

export function downloadText(filename: string, content: string, mime = 'text/plain;charset=utf-8'): void {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}
