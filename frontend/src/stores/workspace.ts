import { computed, reactive, watch } from 'vue'

import { api, errorMessage } from '@/api/client'
import { useToast } from '@/composables/useToast'
import type {
  CheckDepth,
  CheckResult,
  DocumentDetail,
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
  saved: { edits: null as number | null, note: null as number | null },
  saving: false,
  noteSource: '',
})

let timer: ProgressTimer = null
let revision = 0

export const savedId = computed(() => workspace.saved[workspace.activeTab])
export const activeResult = computed(() =>
  workspace.activeTab === 'note' ? workspace.note : workspace.check,
)

// При смене черновика не применяем ответы на предыдущий запрос.
watch(() => workspace.text, resetResults, { flush: 'sync' })
watch(() => workspace.title, () => { workspace.saved.edits = null }, { flush: 'sync' })
watch(() => workspace.note?.title, () => { workspace.saved.note = null }, { flush: 'sync' })

export const currentText = computed(() => {
  if (!workspace.check) return workspace.text
  return applyEdits(workspace.check.original, workspace.check.edits, workspace.accepted)
})

watch(currentText, () => { workspace.saved.edits = null }, { flush: 'sync' })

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
    })
    if (request !== revision) return
    workspace.check = result
    workspace.note = null
    workspace.saved = { edits: null, note: null }
    workspace.accepted = new Set(result.edits.map((edit) => edit.id))
    workspace.activeTab = 'edits'
    if (result.counts.total === 0) {
      toast().success('Ошибок не найдено', 'Текст выглядит аккуратно — можно оформлять конспект.')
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
    workspace.saved.note = null
    workspace.activeTab = 'note'
    toast().success('Конспект готов', `«${result.title}» — проверьте и сохраните результат.`)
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
  workspace.saved = { edits: null, note: null }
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
        : 'Ошибок не найдено — конспект уже собран.',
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
  workspace.saved = { edits: null, note: null }
  workspace.activeTab = 'edits'
}

export function setText(text: string): void {
  workspace.text = text
  resetResults()
}

export function loadDocument(document: DocumentDetail): void {
  resetResults()
  workspace.title = ''
  if (document.kind === 'note') {
    workspace.text = document.source_text
    workspace.check = null
    workspace.note = {
      title: document.title,
      markdown: document.result_text,
      source_chars: document.source_text.length,
      engine: document.engine?.startsWith('llm') ? 'llm' : 'local',
      model: document.engine?.startsWith('llm:') ? document.engine.slice(4) : null,
      elapsed_ms: 0,
      warnings: [],
    }
    workspace.accepted = new Set()
    workspace.activeTab = 'note'
    workspace.saved[workspace.activeTab] = document.id
  } else {
    workspace.text = document.result_text || document.source_text
    workspace.check = null
    workspace.note = null
    workspace.accepted = new Set()
    workspace.activeTab = 'edits'
    workspace.saved[workspace.activeTab] = document.id
  }
}

export async function saveResult(): Promise<void> {
  if (!workspace.check && !workspace.note) {
    toast().info('Пока нечего сохранять', 'Сначала проверьте текст или соберите конспект.')
    return
  }

  if (workspace.saving || savedId.value) return
  const tab = workspace.activeTab
  const isNote = tab === 'note'
  const resultText = isNote ? noteMarkdown.value : currentText.value
  const fallbackDate = new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date())
  const title = isNote
    ? workspace.note?.title.trim() || 'Конспект'
    : workspace.title.trim() || `Проверенный текст — ${fallbackDate}`
  const engineSource = activeResult.value
  const engine = engineSource
    ? `${engineSource.engine}${engineSource.model ? `:${engineSource.model}` : ''}`
    : null

  workspace.saving = true
  try {
    const saved = await api.saveDocument({
      title,
      source_text: workspace.text,
      result_text: resultText,
      kind: isNote ? 'note' : 'check',
      engine,
    })
    const unchanged = isNote
      ? workspace.note === engineSource && resultText === noteMarkdown.value
      : workspace.check === engineSource && resultText === currentText.value
    if (unchanged) workspace.saved[tab] = saved.id
    toast().success('Сохранено в историю', `Документ «${title}» добавлен в историю.`)
  } catch (error) {
    toast().error('Не удалось сохранить', errorMessage(error))
  } finally {
    workspace.saving = false
  }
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
