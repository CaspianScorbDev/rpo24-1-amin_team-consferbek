import { computed, reactive, watch } from 'vue'

import { api, errorMessage } from '@/api/client'
import { useToast } from '@/composables/useToast'
import type {
  CheckDepth,
  CheckResult,
  EngineMode,
  NoteStyle,
  StructureResult,
} from '@/types'
import { withMarkdownTitle } from '@/utils/markdown'
import { applyEdits, downloadText, safeFilename } from '@/utils/text'

export const MAX_TEXT_LENGTH = 10_000

export const DEMO_TEXT = `Конспект по теме «Орфография и пунктуация»

орфография — это раздел языкознания, который изучает правила написания слов. пунктуация изучает знаки препинания.Вместе они помогают тексту быть понятным.

Например ,запятая может менять смысл предложения: казнить нельзя помиловать. Поэтому перед сдачей конспекта нужно проверять текст,исправлять ашыбки и оформлять мысли в структуру.

Структура конспекта

конспект должен иметь заголовки, списки и логические блоки. Без структуры сложно читать. Проверка занимает время, но помогает получить качественный результат.`

export type ResultTab = 'edits' | 'note'

type ProgressTimer = number | null

export const workspace = reactive({
  text: '',
  title: '',
  terms: '',
  mode: 'auto' as EngineMode,
  depth: 'punctuation' as CheckDepth,
  style: 'academic' as NoteStyle,
  check: null as CheckResult | null,
  note: null as StructureResult | null,
  accepted: new Set<number>(),
  activeTab: 'edits' as ResultTab,
  busy: false,
  stage: '',
  progress: 0,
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
watch(() => workspace.terms, resetResults, { flush: 'sync' })

const protectedTerms = computed(() => workspace.terms.split(/[,;\n]/).map(term => term.trim()).filter(Boolean))

export const currentText = computed(() => {
  if (!workspace.check) return workspace.text
  return applyEdits(workspace.check.original, workspace.check.edits, workspace.accepted)
})

export const hasResult = computed(() => Boolean(workspace.check || workspace.note))

export const acceptedCount = computed(() =>
  workspace.check ? workspace.check.edits.filter((edit) => workspace.accepted.has(edit.id)).length : 0,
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

function startProgress(stage: string): void {
  stopTimer()
  workspace.busy = true
  workspace.stage = stage
  workspace.progress = 7
  workspace.elapsed = 0
  timer = window.setInterval(() => {
    workspace.elapsed += 1
    const step = workspace.progress < 55 ? 3 : workspace.progress < 80 ? 1.5 : 0.6
    workspace.progress = Math.min(93, workspace.progress + step)
  }, 1000)
}

function setStage(stage: string): void {
  workspace.stage = stage
}

function stopProgress(): void {
  stopTimer()
  workspace.progress = 100
  workspace.busy = false
}

function ensureText(): boolean {
  if (protectedTerms.value.length > 100 || protectedTerms.value.some(term => Array.from(term).length > 80)) {
    toast().error('Слишком большой словарь', 'Укажите до 100 терминов, каждый не длиннее 80 знаков.')
    return false
  }
  if (!workspace.text.trim()) {
    toast().error('Нет текста', 'Вставьте черновик или загрузите текстовый файл.')
    return false
  }
  if (Array.from(workspace.text).length > MAX_TEXT_LENGTH) {
    toast().error(
      'Текст слишком длинный',
      `Максимум — ${MAX_TEXT_LENGTH.toLocaleString('ru-RU')} знаков, сейчас ${Array.from(workspace.text).length.toLocaleString('ru-RU')}.`,
    )
    return false
  }
  return true
}

export async function runCheck(): Promise<void> {
  if (workspace.busy || !ensureText()) return
  const request = revision
  startProgress('Проверяем орфографию, пунктуацию и пробелы')
  try {
    const result = await api.check({
      text: workspace.text,
      mode: workspace.mode,
      depth: workspace.depth,
      protected_terms: protectedTerms.value,
    })
    if (request !== revision) return
    workspace.check = result
    workspace.note = null
    workspace.accepted = new Set(result.edits.map((edit) => edit.id))
    workspace.activeTab = 'edits'
    if (result.counts.total === 0) {
      toast().info('Правок не предложено', 'Проверьте текст самостоятельно — можно оформить конспект.')
    } else {
      toast().success(
        'Проверка завершена',
        `Найдено правок: ${result.counts.total}. Примите или отклоните каждую.`,
      )
    }
  } catch (error) {
    if (request !== revision) return
    toast().error('Не удалось проверить текст', errorMessage(error))
  } finally {
    if (request === revision) stopProgress()
  }
}

export async function runStructure(): Promise<void> {
  if (workspace.busy || !ensureText()) return
  const request = revision
  const source = workspace.check ? currentText.value : workspace.text
  startProgress('Собираем структурированный конспект')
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
    toast().success('Конспект готов', `«${result.title}» — проверьте и скачайте результат.`)
  } catch (error) {
    if (request !== revision) return
    toast().error('Не удалось собрать конспект', errorMessage(error))
  } finally {
    if (request === revision) stopProgress()
  }
}

export async function runAll(): Promise<void> {
  if (workspace.busy || !ensureText()) return
  const request = revision
  startProgress('Проверяем орфографию и пунктуацию')

  let check: CheckResult
  try {
    check = await api.check({
      text: workspace.text,
      mode: workspace.mode,
      depth: workspace.depth,
      protected_terms: protectedTerms.value,
    })
  } catch (error) {
    if (request !== revision) return
    toast().error('Не удалось проверить текст', errorMessage(error))
    stopProgress()
    return
  }

  if (request !== revision) return
  workspace.check = check
  workspace.note = null
  workspace.noteSource = ''
  workspace.accepted = new Set(check.edits.map((edit) => edit.id))
  workspace.activeTab = 'edits'
  workspace.progress = Math.max(workspace.progress, 50)
  setStage('Собираем структурированный конспект')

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
    toast().success(
      'Готово: проверка и конспект',
      check.counts.total
        ? `Найдено правок: ${check.counts.total}. Проверьте их и при необходимости обновите конспект.`
        : 'Правок не предложено — конспект уже собран.',
    )
  } catch (error) {
    if (request !== revision) return
    toast().error(
      'Конспект не собрался',
      `${errorMessage(error)} Проверка при этом сохранена в результате.`,
    )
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
    downloadText(
      safeFilename(title, 'md'),
      noteMarkdown.value,
      'text/markdown;charset=utf-8',
    )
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
  const text = workspace.activeTab === 'note' ? noteMarkdown.value : workspace.check ? currentText.value : ''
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
