import { computed, reactive, watch } from 'vue'

import { api, errorMessage } from '@/api/client'
import { useToast } from '@/composables/useToast'
import type { CheckDepth, CheckResult, EngineMode, NoteStyle, StructureResult } from '@/types'
import { draftIssue } from '@/utils/draft'
import { withMarkdownTitle } from '@/utils/markdown'
import { applyEdits, downloadText, safeFilename } from '@/utils/text'

export const DEMO_TEXT = `Конспект по теме «Орфография и пунктуация»

орфография — это раздел языкознания, который изучает правила написания слов. пунктуация изучает знаки препинания.Вместе они помогают тексту быть понятным.

Например ,запятая может менять смысл предложения: казнить нельзя помиловать. Поэтому перед сдачей конспекта нужно проверять текст,исправлять ашыбки и оформлять мысли в структуру.

Структура конспекта

конспект должен иметь заголовки, списки и логические блоки. Без структуры сложно читать. Проверка занимает время, но помогает получить качественный результат.`

export type ResultTab = 'edits' | 'note'

type ProgressTimer = number | null
type Job = 'all' | 'check' | 'structure'

export const workspace = reactive({
  text: '',
  title: '',
  mode: 'auto' as EngineMode,
  depth: 'punctuation' as CheckDepth,
  style: 'academic' as NoteStyle,
  check: null as CheckResult | null,
  note: null as StructureResult | null,
  accepted: new Set<number>(),
  activeTab: 'edits' as ResultTab,
  busy: false,
  stage: '' as '' | 'Проверяем текст' | 'Собираем конспект',
  job: 'all' as Job,
  failure: null as { title: string; message: string; retry: Job } | null,
  elapsed: 0,
  noteSource: '',
})

let timer: ProgressTimer = null
let revision = 0

export const activeResult = computed(() =>
  workspace.activeTab === 'note' ? workspace.note : workspace.check,
)

// При смене черновика не применяем ответы на предыдущий запрос.
watch(() => workspace.text, resetResults, { flush: 'sync' })

export const currentText = computed(() => {
  if (!workspace.check) return workspace.text
  return applyEdits(workspace.check.original, workspace.check.edits, workspace.accepted)
})

export const hasResult = computed(() => Boolean(workspace.check || workspace.note))

export const acceptedCount = computed(() =>
  workspace.check
    ? workspace.check.edits.filter((edit) => workspace.accepted.has(edit.id)).length
    : 0,
)

export const noteMarkdown = computed(() =>
  workspace.note ? withMarkdownTitle(workspace.note.markdown, workspace.note.title) : '',
)

function toast() {
  return useToast()
}

function stopTimer(): void {
  if (timer !== null) {
    window.clearInterval(timer)
    timer = null
  }
}

function startProgress(stage: typeof workspace.stage, job: Job): void {
  stopTimer()
  workspace.busy = true
  workspace.stage = stage
  workspace.job = job
  workspace.failure = null
  workspace.elapsed = 0
  timer = window.setInterval(() => {
    workspace.elapsed += 1
  }, 1000)
}

function setStage(stage: typeof workspace.stage): void {
  workspace.stage = stage
}

function stopProgress(): void {
  stopTimer()
  workspace.busy = false
}

function fail(title: string, error: unknown, retry: Job): void {
  workspace.failure = { title, message: errorMessage(error), retry }
}

export function retryJob(): void {
  const job = workspace.failure?.retry
  if (job) void { check: runCheck, structure: runStructure, all: runAll }[job]()
}

function ensureText(): boolean {
  const issue = draftIssue(workspace.text)
  if (issue) {
    toast().error('Проверьте черновик', issue)
    return false
  }
  return true
}

export async function runCheck(): Promise<void> {
  if (workspace.busy || !ensureText()) return
  const request = revision
  startProgress('Проверяем текст', 'check')
  try {
    const result = await api.check({
      text: workspace.text,
      mode: workspace.mode,
      depth: workspace.depth,
    })
    if (request !== revision) return
    workspace.check = result
    workspace.note = null
    workspace.accepted = new Set(result.edits.map((edit) => edit.id))
    workspace.activeTab = 'edits'
  } catch (error) {
    if (request !== revision) return
    fail('Не удалось проверить текст', error, workspace.job)
  } finally {
    if (request === revision) stopProgress()
  }
}

export async function runStructure(): Promise<void> {
  if (workspace.busy || !ensureText()) return
  const request = revision
  const source = workspace.check ? currentText.value : workspace.text
  startProgress('Собираем конспект', 'structure')
  try {
    const result = await api.structure({
      text: source,
      mode: workspace.mode,
      title: workspace.title.trim() || undefined,
      style: workspace.style,
    })
    if (request !== revision) return
    workspace.noteSource = source
    workspace.note = result
    workspace.activeTab = 'note'
  } catch (error) {
    if (request !== revision) return
    fail('Не удалось собрать конспект', error, 'structure')
  } finally {
    if (request === revision) stopProgress()
  }
}

export async function runAll(): Promise<void> {
  if (workspace.busy || !ensureText()) return
  const request = revision
  startProgress('Проверяем текст', 'all')

  let check: CheckResult
  try {
    check = await api.check({
      text: workspace.text,
      mode: workspace.mode,
      depth: workspace.depth,
    })
  } catch (error) {
    if (request !== revision) return
    fail('Не удалось проверить текст', error, workspace.job)
    stopProgress()
    return
  }

  if (request !== revision) return
  workspace.check = check
  workspace.note = null
  workspace.accepted = new Set(check.edits.map((edit) => edit.id))
  workspace.activeTab = 'edits'
  setStage('Собираем конспект')

  try {
    const corrected = applyEdits(check.original, check.edits, workspace.accepted)
    const note = await api.structure({
      text: corrected,
      mode: workspace.mode,
      title: workspace.title.trim() || undefined,
      style: workspace.style,
    })
    if (request !== revision) return
    workspace.noteSource = corrected
    workspace.note = note
  } catch (error) {
    if (request !== revision) return
    fail('Правки готовы, но конспект не собран', error, 'structure')
  } finally {
    if (request === revision) stopProgress()
  }
}

export function toggleEdit(id: number): void {
  if (workspace.accepted.has(id)) {
    workspace.accepted.delete(id)
  } else {
    workspace.accepted.add(id)
  }
}

export function acceptAllEdits(): void {
  if (!workspace.check) return
  workspace.accepted = new Set(workspace.check.edits.map((edit) => edit.id))
}

export function rejectAllEdits(): void {
  workspace.accepted = new Set()
}

export function loadDemo(): void {
  workspace.text = DEMO_TEXT
  workspace.title = ''
  resetResults()
}

export function clearWorkspace(): void {
  workspace.text = ''
  workspace.title = ''
  resetResults()
}

export function resetResults(): void {
  revision++
  workspace.failure = null
  stopProgress()
  workspace.noteSource = ''
  workspace.check = null
  workspace.note = null
  workspace.accepted = new Set()
  workspace.activeTab = 'edits'
}

export function setText(text: string): void {
  workspace.text = text
  resetResults()
}

export function downloadResult(): void {
  if (workspace.activeTab === 'note' && workspace.note) {
    const title = workspace.note.title || 'Конспект'
    downloadText(safeFilename(title, 'md'), noteMarkdown.value, 'text/markdown;charset=utf-8')
    toast().success('Файл скачан', `${safeFilename(title, 'md')}`)
    return
  }
  if (workspace.check) {
    const title = workspace.title.trim() || 'Проверенный текст'
    downloadText(safeFilename(title, 'txt'), currentText.value)
    toast().success('Файл скачан', `${safeFilename(title, 'txt')}`)
    return
  }
  toast().info('Пока нечего скачивать', 'Сначала обработайте текст.')
}

export async function copyResult(): Promise<void> {
  const text =
    workspace.activeTab === 'note' ? noteMarkdown.value : workspace.check ? currentText.value : ''
  if (!text) {
    toast().info('Пока нечего копировать', 'Сначала обработайте текст.')
    return
  }
  try {
    await navigator.clipboard.writeText(text)
    toast().success('Скопировано', 'Результат в буфере обмена.')
  } catch {
    toast().error('Не удалось скопировать', 'Браузер запретил доступ к буферу обмена.')
  }
}
