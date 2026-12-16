<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'

import AppIcon from '@/components/AppIcon.vue'
import EditCard from '@/components/EditCard.vue'
import NotePreview from '@/components/NotePreview.vue'
import { serviceStatus } from '@/stores/status'
import {
  acceptAllEdits,
  acceptedCount,
  activeResult,
  copyResult,
  currentText,
  downloadResult,
  rejectAllEdits,
  retryJob,
  runStructure,
  toggleEdit,
  workspace,
} from '@/stores/workspace'
import { formatElapsed, pluralRu } from '@/utils/text'

const check = computed(() => workspace.check)
const note = computed(() => workspace.note)
const showPreview = ref(false)
const panel = ref<HTMLElement | null>(null)
const body = ref<HTMLElement | null>(null)

watch(
  () => workspace.busy,
  async (busy) => {
    await nextTick()
    if (!panel.value) return
    if (body.value) body.value.scrollTop = 0
    if (
      busy ||
      (panel.value.contains(document.activeElement) &&
        (workspace.failure || check.value || note.value))
    ) {
      panel.value.focus({ preventScroll: true })
      if (window.matchMedia('(max-width: 980px)').matches) {
        panel.value.scrollIntoView({ block: 'start' })
      }
    }
  },
)

const activeTab = computed(() =>
  workspace.activeTab === 'note' && !note.value ? 'edits' : workspace.activeTab,
)

const allAccepted = computed(
  () => Boolean(check.value) && acceptedCount.value === check.value?.edits.length,
)
const noneAccepted = computed(() => acceptedCount.value === 0)

const total = computed(() => check.value?.counts.total ?? 0)
const totalLabel = computed(() => pluralRu(total.value, ['правка', 'правки', 'правок']))
const noteStale = computed(
  () => Boolean(note.value && check.value) && currentText.value !== workspace.noteSource,
)

const warnings = computed(() => {
  const list = [...(check.value?.warnings ?? []), ...(note.value?.warnings ?? [])]
  return [...new Set(list.filter(Boolean))]
})

const typeStats = computed(() => {
  const counts = check.value?.counts
  if (!counts) return []
  return [
    { key: 'spelling', label: 'орфография', value: counts.spelling },
    { key: 'punctuation', label: 'пунктуация', value: counts.punctuation },
    { key: 'spacing', label: 'пробелы', value: counts.spacing },
    { key: 'case', label: 'регистр', value: counts.case },
    { key: 'wording', label: 'формулировки', value: counts.wording },
  ].filter((item) => item.value > 0)
})

const processingSteps = computed(() => {
  const structuring = workspace.stage === 'Собираем конспект'
  const steps: Array<{ label: string; state: 'done' | 'active' | 'waiting' }> = []
  if (workspace.job !== 'structure') {
    steps.push({
      label: 'Проверка текста',
      state: structuring ? 'done' : 'active',
    })
  }
  if (workspace.job !== 'check') {
    steps.push({ label: 'Оформление конспекта', state: structuring ? 'active' : 'waiting' })
  }
  return steps
})

function engineLabel(source: { engine: string; model: string | null } | null): string {
  if (!source) return ''
  if (source.engine === 'llm') {
    return source.model ?? 'Ollama'
  }
  return 'Встроенный движок'
}

function setTab(tab: 'edits' | 'note'): void {
  if (tab === 'note' && !note.value) return
  if (tab === 'edits' && !check.value) return
  workspace.activeTab = tab
}
</script>

<template>
  <section ref="panel" class="card result-card" tabindex="-1" aria-labelledby="result-title">
    <header class="result-head">
      <div class="result-heading">
        <div class="heading-line">
          <h2 id="result-title" aria-live="polite">
            {{
              workspace.busy
                ? 'Обработка'
                : workspace.failure
                  ? 'Ошибка обработки'
                  : activeTab === 'note' && note
                    ? 'Готовый конспект'
                    : check
                      ? 'Проверка текста'
                      : 'Результат'
            }}
          </h2>
          <span
            v-if="(check || note) && !workspace.busy"
            class="chip"
            :class="activeResult?.engine === 'llm' ? 'chip--brand' : 'chip--amber'"
          >
            <AppIcon :name="activeResult?.engine === 'llm' ? 'sparkles' : 'shield'" :size="13" />
            {{ engineLabel(activeResult) }}
          </span>
          <span v-if="(check || note) && !workspace.busy" class="chip chip--outline">
            <AppIcon name="clock" :size="13" />
            {{ formatElapsed(activeResult?.elapsed_ms ?? 0) }}
          </span>
        </div>
      </div>

      <div v-if="(check || note) && !workspace.busy" class="result-tools">
        <button type="button" class="btn btn--secondary btn--sm" @click="copyResult">
          <AppIcon name="copy" :size="16" /> Скопировать
        </button>
        <button type="button" class="btn btn--soft btn--sm" @click="downloadResult">
          <AppIcon name="download" :size="16" /> Скачать {{ activeTab === 'note' ? 'MD' : 'TXT' }}
        </button>
      </div>
    </header>

    <div ref="body" class="result-body">
      <div v-if="workspace.failure" class="failure" role="alert">
        <h3>{{ workspace.failure.title }}</h3>
        <p>{{ workspace.failure.message }}</p>
        <p>Черновик сохранён в поле ввода. Повторите попытку или выберите режим «Без ИИ».</p>
        <button type="button" class="btn btn--secondary" @click="retryJob">
          Повторить попытку
        </button>
      </div>
      <!-- Обработка -->
      <div v-if="workspace.busy" class="processing">
        <div class="processing-orb">
          <span class="orb-ring orb-ring--one"></span>
          <span class="orb-ring orb-ring--two"></span>
          <span class="orb-core"><AppIcon name="sparkles" :size="26" /></span>
        </div>
        <h3 aria-live="polite">{{ workspace.stage || 'Обрабатываем текст' }}</h3>
        <p class="processing-note">
          {{ workspace.elapsed }} с
          <span v-if="workspace.mode !== 'local'"
            >· первый запуск модели может занять несколько минут</span
          >
        </p>

        <div class="progress-track">
          <span class="progress-fill"></span>
        </div>

        <ul class="processing-steps">
          <li v-for="step in processingSteps" :key="step.label" :class="`step-${step.state}`">
            <span class="step-icon">
              <AppIcon
                :name="
                  step.state === 'done' ? 'check' : step.state === 'active' ? 'refresh' : 'clock'
                "
                :size="14"
              />
            </span>
            <span>{{ step.label }}</span>
          </li>
        </ul>

        <p
          v-if="
            workspace.mode === 'local' ||
            (workspace.mode === 'auto' &&
              serviceStatus.data &&
              !serviceStatus.data.ollama_available)
          "
          class="processing-hint"
        >
          Обработка встроенными правилами без языковой модели.
        </p>
        <p v-else class="processing-hint">
          Модель работает на вашем компьютере. Текст никуда не отправляется.
        </p>
      </div>

      <!-- Пустое состояние -->
      <div v-else-if="!check && !note && !workspace.failure" class="empty-state">
        <div class="empty-art" aria-hidden="true">
          <span class="art-orbit"></span>
          <span class="art-sheet art-sheet--back"></span>
          <span class="art-sheet art-sheet--mid"></span>
          <span class="art-sheet art-sheet--front">
            <span class="art-label">Конспект</span>
            <span class="art-line art-line--80"></span>
            <span class="art-line art-line--64"></span>
            <span class="art-line art-line--72"></span>
            <span class="art-line art-line--48"></span>
            <span class="art-check"><AppIcon name="check" :size="14" :stroke-width="2.6" /></span>
          </span>
          <span class="art-spark art-spark--one">✦</span>
          <span class="art-spark art-spark--two">✦</span>
        </div>

        <h3>{{ workspace.text.trim() ? 'Черновик добавлен' : 'От текста к конспекту' }}</h3>
        <p class="empty-lead">
          {{
            workspace.text.trim()
              ? 'Нажмите «Проверить и оформить», чтобы увидеть правки и готовый конспект.'
              : 'Добавьте текст или вставьте пример. После обработки здесь появятся правки и конспект.'
          }}
        </p>

        <ul class="empty-features">
          <li>
            <span class="feature-icon feature-icon--violet"
              ><AppIcon name="check" :size="15"
            /></span>
            <div>
              <strong>Выбор правок</strong>
              <span>Принимайте или отклоняйте каждое изменение</span>
            </div>
          </li>
          <li>
            <span class="feature-icon feature-icon--teal"
              ><AppIcon name="document" :size="15"
            /></span>
            <div>
              <strong>Структура конспекта</strong>
              <span>Заголовки, списки и логические блоки</span>
            </div>
          </li>
          <li>
            <span class="feature-icon feature-icon--amber"
              ><AppIcon name="download" :size="15"
            /></span>
            <div>
              <strong>Экспорт результата</strong>
              <span>Проверенный текст в TXT, конспект в Markdown</span>
            </div>
          </li>
        </ul>
      </div>

      <!-- Результат -->
      <div v-else-if="check || note" class="result-content">
        <div v-if="check || note" class="tabs" role="group" aria-label="Результаты">
          <button
            v-if="check"
            type="button"
            class="tab"
            :class="{ 'is-active': activeTab === 'edits' }"
            :aria-pressed="activeTab === 'edits'"
            @click="setTab('edits')"
          >
            <AppIcon name="check" :size="15" />
            <span>Правки</span>
            <span class="badge">{{ check.counts.total }}</span>
          </button>
          <button
            v-if="note"
            type="button"
            class="tab"
            :class="{ 'is-active': activeTab === 'note' }"
            :aria-pressed="activeTab === 'note'"
            @click="setTab('note')"
          >
            <AppIcon name="document" :size="15" />
            <span>Конспект</span>
          </button>
        </div>

        <div v-if="warnings.length" class="warnings">
          <span class="warning-icon"><AppIcon name="alert" :size="15" /></span>
          <div>
            <p v-for="warning in warnings" :key="warning">{{ warning }}</p>
          </div>
        </div>

        <div v-if="noteStale" class="stale-banner">
          <div>
            <strong>Текст изменился после сборки конспекта</strong>
            <p>Обновите конспект, чтобы учесть выбранные правки.</p>
          </div>
          <button type="button" class="btn btn--soft btn--sm" @click="runStructure">
            <AppIcon name="refresh" :size="15" />
            Обновить
          </button>
        </div>

        <template v-if="activeTab === 'edits' && check">
          <div class="summary-box">
            <div class="summary-count">
              <strong>{{ check.counts.total }}</strong>
              <span>{{ totalLabel }}</span>
            </div>
            <div class="summary-info">
              <p>{{ check.summary }}</p>
              <div class="summary-chips">
                <span
                  v-for="item in typeStats"
                  :key="item.key"
                  class="type-chip"
                  :class="`type-chip--${item.key}`"
                >
                  {{ item.value }} · {{ item.label }}
                </span>
                <span v-if="!typeStats.length" class="chip chip--green">
                  <AppIcon name="check" :size="13" />
                  Чистый текст
                </span>
              </div>
            </div>
            <div v-if="check.counts.total" class="summary-actions">
              <button
                type="button"
                class="btn btn--secondary btn--sm"
                :disabled="allAccepted"
                @click="acceptAllEdits"
              >
                Принять все
              </button>
              <button
                type="button"
                class="btn btn--ghost btn--sm"
                :disabled="noneAccepted"
                @click="rejectAllEdits"
              >
                Отклонить все
              </button>
            </div>
          </div>

          <p v-if="check.counts.total" class="bulk-note">
            Принято правок — {{ acceptedCount }} из {{ total }}.
          </p>

          <div v-if="check.edits.length" class="edits-list">
            <EditCard
              v-for="(edit, index) in check.edits"
              :key="edit.id"
              :edit="edit"
              :index="index + 1"
              :accepted="workspace.accepted.has(edit.id)"
              @toggle="toggleEdit"
            />
          </div>

          <div v-else class="clean-state">
            <span class="clean-icon"><AppIcon name="check" :size="22" :stroke-width="2.2" /></span>
            <div>
              <strong>Ошибок не найдено</strong>
              <p>Текст выглядит аккуратно. Можно сразу собирать конспект.</p>
            </div>
          </div>

          <section class="preview-block">
            <header class="preview-head">
              <div>
                <h4>Итоговый текст</h4>
                <span>{{ Array.from(currentText).length.toLocaleString('ru-RU') }} знаков</span>
              </div>
              <div class="preview-actions">
                <button
                  type="button"
                  class="icon-btn"
                  title="Скопировать текст"
                  @click="copyResult"
                >
                  <AppIcon name="copy" :size="15" />
                </button>
                <button
                  type="button"
                  class="btn btn--ghost btn--sm"
                  @click="showPreview = !showPreview"
                >
                  {{ showPreview ? 'Скрыть' : 'Показать' }}
                </button>
              </div>
            </header>
            <div v-if="showPreview" class="preview-text">{{ currentText }}</div>
          </section>

          <div class="bottom-actions">
            <button type="button" class="btn btn--soft" @click="runStructure">
              <AppIcon name="sparkles" :size="16" />
              {{ note ? 'Пересобрать конспект' : 'Собрать конспект' }}
            </button>
          </div>
        </template>

        <NotePreview v-else-if="activeTab === 'note' && note" />
      </div>
    </div>
  </section>
</template>

<style scoped>
.result-card {
  display: flex;
  flex-direction: column;
  min-height: 560px;
  overflow: hidden;
}

.result-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  padding: 20px 22px 15px;
  border-bottom: 1px solid var(--border);
  background: linear-gradient(180deg, rgba(250, 250, 255, 0.85), rgba(255, 255, 255, 0));
}

.eyebrow {
  display: block;
  margin-bottom: 4px;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.15em;
  text-transform: uppercase;
  color: var(--muted-2);
}

.heading-line {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.heading-line h2 {
  font-size: 17px;
  font-weight: 650;
}

.result-tools {
  display: flex;
  align-items: center;
  gap: 2px;
  flex: none;
  padding-top: 2px;
}

.result-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 18px 22px 22px;
  scrollbar-gutter: stable;
}

/* ---------- Обработка ---------- */

.processing {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 460px;
  text-align: center;
  padding: 20px 10px;
}

.processing-orb {
  position: relative;
  display: grid;
  place-items: center;
  width: 108px;
  height: 108px;
  margin-bottom: 22px;
}

.orb-ring {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  border: 1px solid rgba(107, 108, 230, 0.25);
}

.orb-ring--one {
  animation: orbit 2.4s linear infinite;
  border-top-color: rgba(107, 108, 230, 0.8);
}

.orb-ring--two {
  inset: 12px;
  animation: orbit 1.7s linear infinite reverse;
  border-bottom-color: rgba(15, 159, 154, 0.8);
}

@keyframes orbit {
  to {
    transform: rotate(360deg);
  }
}

.orb-core {
  display: grid;
  place-items: center;
  width: 58px;
  height: 58px;
  border-radius: 50%;
  background: linear-gradient(145deg, #6a6cf0, #7c5cf5);
  color: #fff;
  box-shadow: 0 14px 30px -12px rgba(90, 91, 214, 0.75);
}

.processing h3 {
  font-size: 17px;
  font-weight: 650;
}

.processing-note {
  margin-top: 5px;
  font-size: 12.5px;
  color: var(--muted-2);
}

.progress-track {
  width: min(320px, 100%);
  height: 6px;
  margin: 22px 0 18px;
  border-radius: 999px;
  background: #eceef7;
  overflow: hidden;
}

.progress-fill {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #8b8bf0, #5a5bd6 55%, #0f9f9a);
  transition: width 0.8s linear;
}

.processing-steps {
  display: flex;
  flex-direction: column;
  gap: 7px;
  list-style: none;
  padding: 0;
  margin: 0 0 18px;
  text-align: left;
  width: min(340px, 100%);
}

.processing-steps li {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 8px 11px;
  border-radius: 10px;
  font-size: 12.5px;
  border: 1px solid var(--border);
  background: var(--surface-soft);
  color: var(--muted);
}

.processing-steps .step-active {
  background: var(--brand-soft);
  border-color: var(--brand-line);
  color: var(--brand-strong);
  font-weight: 600;
}

.processing-steps .step-done {
  color: var(--green);
  background: #f4fcf8;
  border-color: #d8eee2;
}

.processing-steps .step-waiting {
  opacity: 0.65;
}

.step-icon {
  display: inline-flex;
}

.step-active .step-icon {
  animation: spin 1.8s linear infinite;
}

.processing-hint {
  max-width: 360px;
  font-size: 11.5px;
  color: var(--muted-2);
  line-height: 1.5;
}

/* ---------- Пустое состояние ---------- */

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 470px;
  text-align: center;
  padding: 16px 12px;
}

.empty-art {
  position: relative;
  width: 176px;
  height: 150px;
  margin-bottom: 22px;
}

.art-sheet {
  position: absolute;
  display: block;
  width: 116px;
  height: 138px;
  border-radius: 12px;
  background: #fff;
  border: 1px solid #e1e5f1;
  box-shadow: 0 14px 30px -20px rgba(20, 24, 50, 0.35);
}

.art-sheet--back {
  left: 12px;
  top: 10px;
  transform: rotate(-9deg);
  background: #f3f4ff;
  border-color: #dcdef8;
}

.art-sheet--mid {
  left: 34px;
  top: 4px;
  transform: rotate(5deg);
  background: #fbfbff;
}

.art-sheet--front {
  left: 26px;
  top: 12px;
  padding: 16px 14px;
  background: #fff;
  z-index: 2;
}

.art-label {
  display: block;
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--brand);
  margin-bottom: 12px;
}

.art-line {
  display: block;
  height: 5px;
  border-radius: 99px;
  background: #e8eaf3;
  margin-bottom: 7px;
}

.art-line--80 {
  width: 80%;
}
.art-line--64 {
  width: 64%;
}
.art-line--72 {
  width: 72%;
}
.art-line--48 {
  width: 48%;
}

.art-check {
  position: absolute;
  right: 14px;
  bottom: 14px;
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 9px;
  background: var(--green);
  color: #fff;
  box-shadow: 0 6px 14px -6px rgba(20, 163, 95, 0.8);
}

.art-orbit {
  position: absolute;
  inset: -6px 10px 6px 10px;
  border: 1px dashed #d6d9ee;
  border-radius: 50%;
  transform: rotate(-14deg);
}

.art-spark {
  position: absolute;
  color: #c3b6ff;
  font-size: 16px;
  z-index: 3;
}

.art-spark--one {
  top: 8px;
  right: 8px;
  font-size: 20px;
  color: #9f93f7;
}

.art-spark--two {
  bottom: 22px;
  left: 2px;
  font-size: 12px;
  color: #7bd6cf;
}

.empty-state h3 {
  font-size: 18px;
  font-weight: 650;
}

.empty-lead {
  max-width: 340px;
  margin-top: 7px;
  font-size: 13px;
  color: var(--muted);
  line-height: 1.55;
}

.empty-features {
  display: flex;
  flex-direction: column;
  gap: 9px;
  width: min(360px, 100%);
  margin: 22px 0 0;
  padding: 0;
  list-style: none;
  text-align: left;
}

.empty-features li {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--surface-soft);
}

.feature-icon {
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  flex: none;
}

.feature-icon--violet {
  background: var(--brand-soft);
  color: var(--brand-strong);
}
.feature-icon--teal {
  background: #e4f7f5;
  color: #0b7c78;
}
.feature-icon--amber {
  background: var(--amber-soft);
  color: var(--amber);
}

.empty-features strong {
  display: block;
  font-size: 12.5px;
  color: var(--ink);
}

.empty-features span:not(.feature-icon) {
  display: block;
  margin-top: 1px;
  font-size: 11.5px;
  color: var(--muted);
}

/* ---------- Вкладки и результат ---------- */

.tabs {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 4px;
  margin-bottom: 14px;
  border-radius: 12px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
}

.tab {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  flex: 1;
  justify-content: center;
  min-height: 34px;
  padding: 0 12px;
  border-radius: 8px;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--muted);
  transition:
    background-color 0.16s ease,
    color 0.16s ease,
    box-shadow 0.16s ease;
}

.tab:hover:not(.is-active) {
  color: var(--ink-soft);
}

.tab.is-active {
  background: var(--surface);
  color: var(--ink);
  box-shadow: var(--shadow-xs);
}

.tab .badge {
  min-width: 20px;
  height: 20px;
  font-size: 10.5px;
}

.warnings {
  display: flex;
  gap: 9px;
  padding: 10px 12px;
  margin-bottom: 14px;
  border: 1px solid #f3d8a8;
  border-radius: 11px;
  background: var(--amber-soft);
  color: #8a5307;
  font-size: 11.5px;
  line-height: 1.5;
}

.warnings p + p {
  margin-top: 3px;
}

.warning-icon {
  flex: none;
  display: inline-flex;
  padding-top: 1px;
}

.summary-box {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 14px 15px;
  border: 1px solid var(--border);
  border-radius: 14px;
  background: linear-gradient(180deg, #fbfbff, #ffffff);
  flex-wrap: wrap;
}

.summary-count {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-width: 74px;
  padding-right: 16px;
  border-right: 1px solid var(--border);
}

.summary-count strong {
  font-size: 30px;
  font-weight: 700;
  letter-spacing: -0.04em;
  line-height: 1;
  color: var(--brand-strong);
}

.summary-count span {
  margin-top: 4px;
  font-size: 10.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted-2);
}

.summary-info {
  flex: 1;
  min-width: min(160px, 100%);
}

.summary-info > p {
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.45;
}

.summary-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 8px;
}

.type-chip {
  display: inline-flex;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 600;
  background: var(--surface-muted);
  color: var(--muted);
}

.type-chip--spelling {
  background: #f3ecff;
  color: #6b3bc4;
}
.type-chip--punctuation {
  background: #e8f3ff;
  color: #155590;
}
.type-chip--spacing {
  background: #eaf7f2;
  color: #09694e;
}
.type-chip--case {
  background: #fff1e8;
  color: #934608;
}
.type-chip--wording {
  background: #eef1f8;
  color: #505a75;
}

.summary-actions {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.bulk-note {
  margin: 9px 2px 11px;
  font-size: 11.5px;
  color: var(--muted-2);
}

.edits-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.clean-state {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 14px;
  border: 1px solid #d3ecdf;
  border-radius: 13px;
  background: #f7fdf9;
}

.clean-icon {
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: var(--green-soft);
  color: var(--green);
  flex: none;
}

.clean-state strong {
  font-size: 13.5px;
}

.clean-state p {
  margin-top: 2px;
  font-size: 12px;
  color: var(--muted);
}

.stale-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  margin-top: 14px;
  border: 1px solid var(--brand-line);
  border-radius: 12px;
  background: #f7f7ff;
}

.stale-banner strong {
  font-size: 12.5px;
  color: var(--ink);
}

.stale-banner p {
  margin-top: 2px;
  font-size: 11.5px;
  color: var(--muted);
}

.preview-block {
  margin-top: 14px;
  border: 1px solid var(--border);
  border-radius: 13px;
  overflow: hidden;
}

.preview-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 13px;
  background: var(--surface-soft);
}

.preview-head h4 {
  font-size: 12.5px;
  font-weight: 650;
}

.preview-head span {
  display: block;
  margin-top: 1px;
  font-size: 10.5px;
  color: var(--muted-2);
}

.preview-actions {
  display: flex;
  align-items: center;
  gap: 2px;
}

.preview-text {
  max-height: 240px;
  overflow-y: auto;
  padding: 13px 15px;
  border-top: 1px solid var(--border);
  background: #fff;
  white-space: pre-wrap;
  font-size: 13px;
  line-height: 1.65;
  color: var(--ink-soft);
}

.bottom-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
}

@media (min-width: 1101px) {
  .result-card {
    position: sticky;
    top: calc(var(--header-height, 72px) + 16px);
    height: clamp(590px, 72vh, 690px);
    min-height: 560px;
  }
}

@media (max-width: 720px) {
  .result-head {
    padding: 16px 16px 12px;
  }

  .result-body {
    padding: 14px 16px 18px;
  }

  .summary-box {
    gap: 12px;
  }

  .summary-count {
    min-width: 62px;
    padding-right: 12px;
  }

  .summary-actions {
    width: 100%;
  }

  .summary-actions .btn {
    flex: 1;
  }

  .stale-banner {
    flex-direction: column;
    align-items: flex-start;
  }
}
.result-head,
.result-tools,
.tabs,
.preview-head,
.stale-banner,
.summary-box {
  flex-wrap: wrap;
}
.result-head {
  align-items: center;
  gap: 10px;
}
.result-tools {
  max-width: 100%;
}
.result-body,
.result-heading,
.summary-info {
  overflow-wrap: anywhere;
  min-width: 0;
}
.progress-fill {
  width: 40%;
  animation: move 1.6s ease-in-out alternate infinite;
}
@keyframes move {
  to {
    transform: translateX(150%);
  }
}
.failure {
  color: #881a32;
  background: #fff0f2;
  border-radius: 14px;
  padding: 18px;
  margin: 18px;
  display: grid;
  justify-items: start;
  gap: 12px;
}
.failure h3 {
  font-size: 17px;
}
@media (max-width: 480px) {
  .result-tools {
    width: 100%;
    flex-direction: column;
    align-items: stretch;
  }
  .tabs .tab {
    padding-inline: 7px;
    gap: 5px;
  }
  .summary-actions {
    flex-wrap: wrap;
  }
  .empty-state,
  .processing {
    padding: 26px 14px;
  }
}
.result-card:focus {
  outline: none;
}
.result-card:focus-visible {
  box-shadow: 0 0 0 3px #4034be;
}
@media (min-width: 1101px) {
  .result-card:has(.empty-state) {
    height: auto;
    min-height: 607px;
  }
}
</style>
