<script setup lang="ts">
import { computed, ref } from 'vue'

import AppIcon from '@/components/AppIcon.vue'
import { MAX_TEXT_LENGTH, draftIssue } from '@/utils/draft'
import {
  clearWorkspace,
  loadDemo,
  runAll,
  runCheck,
  runStructure,
  setText,
  workspace,
} from '@/stores/workspace'
import { countWords, pluralRu } from '@/utils/text'

const field = ref<HTMLTextAreaElement | null>(null)
const fileError = ref('')
const attempted = ref(false)
const reading = ref(false)
const locked = computed(() => workspace.busy || reading.value)
const issue = computed(
  () => fileError.value || (attempted.value || overLimit.value ? draftIssue(workspace.text) : ''),
)

function resetIssue() {
  fileError.value = ''
  attempted.value = false
}

function submit(action: () => Promise<void>) {
  if (locked.value) return
  fileError.value = ''
  attempted.value = true
  if (issue.value) {
    field.value?.focus()
    return
  }
  attempted.value = false
  void action()
}
const fileInput = ref<HTMLInputElement | null>(null)
const dragging = ref(false)

const chars = computed(() => Array.from(workspace.text).length)
const words = computed(() => countWords(workspace.text))
const overLimit = computed(() => chars.value > MAX_TEXT_LENGTH)
const fillPercent = computed(() => Math.min(100, (chars.value / MAX_TEXT_LENGTH) * 100))

const modeOptions = [
  { value: 'auto', label: 'Авто' },
  { value: 'llm', label: 'Qwen3' },
  { value: 'local', label: 'Без ИИ' },
] as const

const depthOptions = [
  { value: 'spelling', label: 'Только орфография' },
  { value: 'punctuation', label: 'Орфография и пунктуация' },
  { value: 'style', label: 'Плюс стиль' },
] as const

const styleOptions = [
  { value: 'academic', label: 'Академический' },
  { value: 'summary', label: 'Краткий' },
  { value: 'detailed', label: 'Подробный' },
] as const

function openFilePicker(): void {
  fileInput.value?.click()
}

async function readFile(file: File): Promise<void> {
  if (locked.value) return
  resetIssue()
  if (file.size > 4 * MAX_TEXT_LENGTH + 3) {
    fileError.value = 'Файл слишком большой. Разделите его на части до 10 000 знаков.'
    return
  }
  if (!/\.(txt|md|markdown|text)$/i.test(file.name)) {
    fileError.value = 'Формат файла не поддерживается. Выберите TXT или MD.'
    return
  }
  reading.value = true
  try {
    const text = (await file.text()).replace(/\r\n?/g, '\n')
    if (!text.trim()) {
      fileError.value = 'Файл пуст. Выберите другой файл или введите текст вручную.'
      return
    }
    const error = draftIssue(text)
    if (error) {
      fileError.value = error
      return
    }
    if (workspace.text && !window.confirm('Заменить черновик содержимым файла?')) return
    setText(text)
    workspace.title = ''
  } catch {
    fileError.value = 'Не удалось прочитать файл. Сохраните его как TXT и повторите загрузку.'
  } finally {
    reading.value = false
  }
}

function onFileChange(event: Event): void {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) void readFile(file)
  input.value = ''
}

function onDrop(event: DragEvent): void {
  dragging.value = false
  const file = event.dataTransfer?.files?.[0]
  if (file) void readFile(file)
}

function clearText(): void {
  if (!workspace.text) return
  if (window.confirm('Очистить текст и результаты?')) {
    resetIssue()
    clearWorkspace()
  }
}

function insertDemo(): void {
  if (workspace.text && !window.confirm('Заменить черновик примером?')) return
  resetIssue()
  loadDemo()
  field.value?.focus()
}
</script>

<template>
  <section class="card editor-card" :class="{ 'is-dragging': dragging }">
    <input
      ref="fileInput"
      type="file"
      hidden
      accept=".txt,.md,.markdown,text/plain,text/markdown"
      @change="onFileChange"
    />

    <header class="editor-head">
      <div class="head-title">
        <span class="head-icon"><AppIcon name="pen" :size="18" /></span>
        <div>
          <h2><label for="draft">Черновик</label></h2>
        </div>
      </div>
      <div class="head-tools">
        <button type="button" class="btn btn--ghost btn--sm" :disabled="locked" @click="insertDemo">
          <AppIcon name="bulb" :size="15" />
          <span>Вставить пример</span>
        </button>
        <button
          type="button"
          class="btn btn--secondary btn--sm"
          :disabled="locked"
          @click="openFilePicker"
        >
          <AppIcon name="upload" :size="15" />
          <span>Загрузить файл</span>
        </button>
        <button
          type="button"
          class="icon-btn"
          title="Очистить"
          aria-label="Очистить текст и результаты"
          :disabled="locked || !workspace.text"
          @click="clearText"
        >
          <AppIcon name="trash" :size="16" />
        </button>
      </div>
    </header>

    <div
      class="editor-body"
      @dragenter.prevent="dragging = true"
      @dragover.prevent="dragging = true"
      @dragleave.prevent="dragging = false"
      @drop.prevent="onDrop"
    >
      <textarea
        v-model="workspace.text"
        class="editor-area"
        id="draft"
        ref="field"
        placeholder="Напишите или вставьте текст лекции. Сюда также можно перетащить файл TXT или MD."
        spellcheck="false"
        :readonly="locked"
        :aria-invalid="!!issue && !fileError"
        :aria-describedby="issue ? 'draft-error draft-count' : 'draft-count'"
        @input="resetIssue"
        @keydown.ctrl.enter.prevent="submit(runAll)"
      ></textarea>

      <Transition name="fade">
        <div v-if="dragging" class="drop-overlay">
          <span class="drop-icon"><AppIcon name="upload" :size="26" /></span>
          <p>Отпустите файл, чтобы загрузить текст</p>
          <span>Поддерживаются .txt и .md</span>
        </div>
      </Transition>
    </div>

    <div v-if="issue" id="draft-error" class="issue" role="alert">
      <AppIcon name="alert" :size="18" /> {{ issue }}
    </div>
    <div id="draft-count" class="editor-meter">
      <div class="meter-info">
        <span :class="{ 'is-over': overLimit }">
          {{ chars.toLocaleString('ru-RU') }} / {{ MAX_TEXT_LENGTH.toLocaleString('ru-RU') }} знаков
        </span>
        <span class="meter-dot"></span>
        <span
          >{{ words.toLocaleString('ru-RU') }}
          {{ pluralRu(words, ['слово', 'слова', 'слов']) }}</span
        >
      </div>
      <div class="meter-track" aria-hidden="true">
        <span
          class="meter-fill"
          :class="{ 'is-over': overLimit }"
          :style="{ width: `${fillPercent}%` }"
        ></span>
      </div>
    </div>

    <div class="mode">
      <div class="option-block">
        <span class="field-label">Режим обработки</span>
        <div class="segmented mode-segmented" role="group" aria-label="Движок обработки">
          <button
            v-for="option in modeOptions"
            :key="option.value"
            type="button"
            class="segment"
            :class="{ 'is-active': workspace.mode === option.value }"
            :aria-pressed="workspace.mode === option.value"
            :disabled="locked"
            @click="workspace.mode = option.value"
          >
            {{ option.label }}
          </button>
        </div>
      </div>
    </div>
    <details>
      <summary>Параметры проверки и конспекта</summary>
      <div class="editor-options">
        <label class="option-block">
          <span class="field-label">Глубина проверки</span>
          <select v-model="workspace.depth" :disabled="locked" class="select">
            <option v-for="option in depthOptions" :key="option.value" :value="option.value">
              {{ option.label }}
            </option>
          </select>
        </label>

        <label class="option-block">
          <span class="field-label">Стиль конспекта</span>
          <select v-model="workspace.style" :disabled="locked" class="select">
            <option v-for="option in styleOptions" :key="option.value" :value="option.value">
              {{ option.label }}
            </option>
          </select>
        </label>

        <label class="option-block option-block--wide">
          <span class="field-label"
            >Заголовок конспекта <span class="optional">— необязательно</span></span
          >
          <input
            v-model="workspace.title"
            :disabled="locked"
            class="input"
            type="text"
            maxlength="120"
            placeholder="Например, «Пунктуация»"
          />
        </label>
      </div>
    </details>
    <div class="editor-actions">
      <button
        type="button"
        class="btn btn--primary btn--lg action-main"
        :disabled="locked"
        @click="submit(runAll)"
      >
        <span v-if="workspace.busy" class="spinner"></span>
        <AppIcon v-else name="sparkles" :size="18" />
        <span>{{ workspace.busy ? 'Идёт обработка…' : 'Проверить и оформить' }}</span>
        <AppIcon v-if="!workspace.busy" name="arrowRight" :size="17" class="action-arrow" />
      </button>

      <div class="action-secondary">
        <button
          type="button"
          class="btn btn--secondary"
          :disabled="locked"
          @click="submit(runCheck)"
        >
          <AppIcon name="check" :size="16" />
          <span>Только проверка</span>
        </button>
        <button
          type="button"
          class="btn btn--ghost"
          :disabled="locked"
          @click="submit(runStructure)"
        >
          <AppIcon name="document" :size="16" />
          <span>Только конспект</span>
        </button>
      </div>

      <p class="action-hint">Ctrl + Enter запускает проверку и оформление</p>
    </div>
  </section>
</template>

<style scoped>
.editor-card {
  position: relative;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.editor-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 20px 22px 14px;
}

.head-title {
  display: flex;
  align-items: flex-start;
  gap: 11px;
}

.head-icon {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 11px;
  background: var(--brand-soft);
  color: var(--brand-strong);
  flex: none;
}

.head-title h2 {
  font-size: 16px;
  font-weight: 650;
}

.head-title p {
  margin-top: 2px;
  font-size: 12.5px;
  color: var(--muted);
}

.head-tools {
  display: flex;
  align-items: center;
  gap: 6px;
  flex: none;
}

.editor-body {
  position: relative;
  padding: 0 22px;
}

.editor-area {
  display: block;
  width: 100%;
  min-height: 210px;
  max-height: 58vh;
  padding: 15px 16px;
  border: 1px solid var(--border);
  border-radius: 14px;
  background: linear-gradient(180deg, rgba(248, 249, 253, 0.85), rgba(255, 255, 255, 0.96));
  color: var(--ink);
  font-size: 15px;
  line-height: 1.72;
  resize: vertical;
  transition:
    border-color 0.18s ease,
    box-shadow 0.18s ease;
}

.editor-area:focus {
  outline: none;
  border-color: #c3c4f5;
  box-shadow: 0 0 0 4px rgba(90, 91, 214, 0.09);
}

.editor-area::placeholder {
  color: #a3aabd;
}

.drop-overlay {
  position: absolute;
  inset: 0 22px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  border: 2px dashed #a9aaf0;
  border-radius: 14px;
  background: rgba(244, 244, 255, 0.92);
  backdrop-filter: blur(3px);
  text-align: center;
  pointer-events: none;
  z-index: 3;
}

.drop-overlay p {
  font-size: 15px;
  font-weight: 650;
  color: var(--brand-strong);
}

.drop-overlay span {
  font-size: 12.5px;
  color: var(--muted);
}

.drop-icon {
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  border-radius: 16px;
  background: var(--brand-soft);
  color: var(--brand);
  margin-bottom: 4px;
}

.is-dragging .editor-area {
  border-color: #b7b8f2;
}

.editor-meter {
  padding: 10px 22px 0;
}

.meter-info {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11.5px;
  color: var(--muted-2);
}

.meter-info .is-over {
  color: var(--red);
  font-weight: 600;
}

.meter-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: currentColor;
  opacity: 0.7;
}

.meter-track {
  height: 3px;
  margin-top: 7px;
  border-radius: 999px;
  background: #eceef5;
  overflow: hidden;
}

.meter-fill {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #8b8bf0, #5a5bd6);
  transition: width 0.2s ease;
}

.meter-fill.is-over {
  background: var(--red);
}

.editor-options {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr));
  gap: 12px 14px;
  padding: 16px 22px 4px;
}

.option-block {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.option-block--wide {
  grid-column: 1 / -1;
}

.field-label {
  margin-bottom: 6px;
}

.optional {
  font-weight: 500;
  text-transform: none;
  letter-spacing: 0;
  color: var(--muted-2);
}

.mode-segmented {
  display: flex;
  width: 100%;
}

.mode-segmented .segment {
  flex: 1;
  min-width: 0;
  padding-inline: 6px;
}

.editor-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  padding: 16px 22px 20px;
}

.action-main {
  flex: 1 1 240px;
  justify-content: flex-start;
  padding-inline: 20px;
}

.action-arrow {
  margin-left: auto;
  opacity: 0.8;
}

.action-secondary {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.action-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  font-size: 11.5px;
  color: var(--muted-2);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@media (max-width: 1100px) {
  .editor-options {
    grid-template-columns: 1fr 1fr;
  }

  .option-block:first-child {
    grid-column: 1 / -1;
  }
}

@media (max-width: 720px) {
  .editor-head {
    flex-direction: column;
    gap: 12px;
    padding: 18px 16px 12px;
  }

  .head-tools {
    width: 100%;
    justify-content: flex-start;
  }

  .editor-body {
    padding: 0 16px;
  }

  .drop-overlay {
    inset: 0 16px;
  }

  .editor-meter {
    padding: 10px 16px 0;
  }

  .editor-options {
    grid-template-columns: 1fr;
    padding: 14px 16px 2px;
  }

  .option-block--wide {
    grid-column: auto;
  }

  .editor-actions {
    padding: 14px 16px 18px;
  }

  .editor-area {
    min-height: 184px;
    font-size: 14.5px;
  }

  .action-main {
    flex-basis: 100%;
  }
}
.mode {
  padding: 14px 22px 0;
}
details {
  margin: 14px 22px 0;
}
summary {
  cursor: pointer;
  color: var(--brand-strong);
  font-size: 14px;
  font-weight: 600;
}
details .editor-options {
  padding: 12px 0 0;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr));
}
.editor-head,
.head-tools,
.meter-info,
.action-secondary {
  flex-wrap: wrap;
}
.editor-head {
  align-items: center;
  gap: 10px;
}
.head-tools {
  max-width: 100%;
}
.head-tools .btn {
  padding-inline: 9px;
}
.editor-area::placeholder {
  color: #576076;
  opacity: 1;
}
.editor-area[aria-invalid='true'] {
  border: 2px solid #ae283b;
}
.issue {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 12px 16px 0;
  padding: 12px;
  background: #fff0f2;
  color: #951834;
  font-size: 14px;
  border-radius: 10px;
}
.issue svg {
  flex: none;
}
.action-main,
.action-secondary {
  width: 100%;
  flex: auto;
}
.action-arrow {
  margin-left: 0;
}
.action-secondary .btn {
  flex: 1 1 155px;
}
@media (max-width: 720px) {
  .mode {
    padding-inline: 16px;
  }
  details {
    margin-inline: 16px;
  }
  .head-tools {
    justify-content: flex-start;
  }
  .action-hint {
    display: none;
  }
}
@media (max-width: 420px) {
  .head-tools .btn {
    flex: 1;
    padding-inline: 5px;
  }
  .action-main {
    padding-inline: 8px;
  }
  .action-arrow {
    display: none;
  }
  .editor-area {
    font-size: 16px;
  }
  .editor-head {
    align-items: flex-start;
  }
  .select {
    font-size: 13px;
    padding-left: 8px;
  }
}
</style>
