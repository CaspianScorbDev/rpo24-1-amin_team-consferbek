<script setup lang="ts">
import { computed } from 'vue'

import AppIcon from '@/components/AppIcon.vue'
import MarkdownView from '@/components/MarkdownView.vue'
import {
  copyResult,
  downloadResult,
  noteMarkdown,
  saveResult,
  savedId,
  workspace,
} from '@/stores/workspace'
import { countWords, formatElapsed, pluralRu } from '@/utils/text'

const title = computed({
  get: () => workspace.note?.title ?? '',
  set: (value: string) => {
    if (workspace.note) workspace.note.title = value
  },
})

const note = computed(() => workspace.note)
const words = computed(() => countWords(noteMarkdown.value))
const engineLabel = computed(() =>
  note.value?.engine === 'llm'
    ? note.value.model ?? 'Ollama'
    : 'Встроенный движок',
)
</script>

<template>
  <div v-if="note" class="note-view">
    <div class="note-toolbar">
      <div class="note-toolbar-left">
        <span class="chip" :class="note.engine === 'llm' ? 'chip--brand' : 'chip--amber'">
          <AppIcon :name="note.engine === 'llm' ? 'sparkles' : 'shield'" :size="13" />
          {{ engineLabel }}
        </span>
        <span class="chip chip--outline">
          <AppIcon name="clock" :size="13" />
          {{ formatElapsed(note.elapsed_ms) }}
        </span>
        <span v-if="savedId" class="chip chip--green">
          <AppIcon name="check" :size="13" />
          Сохранено
        </span>
      </div>
      <div class="note-toolbar-right">
        <button type="button" class="icon-btn" title="Скопировать Markdown" @click="copyResult">
          <AppIcon name="copy" :size="16" />
        </button>
        <button type="button" class="icon-btn" title="Скачать .md" @click="downloadResult">
          <AppIcon name="download" :size="16" />
        </button>
        <button
          type="button"
          class="btn btn--secondary btn--sm"
          :disabled="workspace.saving || Boolean(savedId)"
          @click="saveResult"
        >
          <AppIcon name="save" :size="15" />
          <span>{{ savedId ? 'В истории' : 'Сохранить' }}</span>
        </button>
      </div>
    </div>

    <div class="note-paper">
      <span class="paper-label">Готовый конспект</span>
      <input
        v-model="title"
        class="note-title"
        type="text"
        maxlength="160"
        aria-label="Заголовок конспекта"
      />
      <div class="note-byline">
        <span>{{ words.toLocaleString('ru-RU') }} {{ pluralRu(words, ['слово', 'слова', 'слов']) }}</span>
        <span class="byline-dot"></span>
        <span>Источник: {{ note.source_chars.toLocaleString('ru-RU') }} знаков</span>
      </div>
      <hr class="note-rule" />
      <MarkdownView :markdown="noteMarkdown" />
    </div>

    <div class="note-footer">
      <p>
        <AppIcon name="info" :size="14" />
        Заголовок можно изменить — он сохранится вместе с конспектом.
      </p>
      <button type="button" class="btn btn--soft btn--sm" @click="downloadResult">
        <AppIcon name="download" :size="15" />
        Скачать Markdown
      </button>
    </div>
  </div>
</template>

<style scoped>
.note-view {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.note-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

.note-toolbar-left,
.note-toolbar-right {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.note-paper {
  position: relative;
  padding: 26px 34px 34px;
  border: 1px solid #eae6da;
  border-radius: 16px;
  background:
    radial-gradient(120% 90% at 0% 0%, rgba(255, 255, 255, 0.9), transparent 55%),
    linear-gradient(180deg, #fffefb 0%, #fdfbf5 100%);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.9),
    0 12px 28px -20px rgba(60, 52, 20, 0.28);
}

.note-paper::before {
  content: '';
  position: absolute;
  top: 0;
  bottom: 0;
  left: 17px;
  width: 1px;
  background: rgba(199, 120, 110, 0.18);
}

.paper-label {
  display: inline-block;
  font-family: var(--font-sans);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #b0a894;
  margin-bottom: 8px;
}

.note-title {
  display: block;
  width: 100%;
  border: 1px solid transparent;
  background: transparent;
  padding: 2px 6px;
  margin-left: -6px;
  border-radius: 8px;
  font-family: var(--font-sans);
  font-size: clamp(21px, 2.1vw, 26px);
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.25;
  color: var(--ink);
  transition:
    border-color 0.16s ease,
    background-color 0.16s ease;
}

.note-title:hover {
  border-color: #e7e1d2;
}

.note-title:focus {
  outline: none;
  background: #fff;
  border-color: #d9d1bc;
}

.note-byline {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 9px;
  font-size: 11.5px;
  color: #9a917c;
}

.byline-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: currentColor;
  opacity: 0.65;
}

.note-rule {
  height: 1px;
  border: 0;
  background: linear-gradient(90deg, #e5dfcc, rgba(229, 223, 204, 0.15));
  margin: 16px 0 18px;
}

.note-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.note-footer p {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  color: var(--muted-2);
}

@media (max-width: 640px) {
  .note-paper {
    padding: 20px 18px 24px;
  }

  .note-paper::before {
    display: none;
  }

  .note-toolbar-right {
    width: 100%;
    justify-content: flex-end;
  }
}
</style>
