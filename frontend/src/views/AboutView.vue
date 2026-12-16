<script setup lang="ts">
import { computed } from 'vue'

import AppIcon from '@/components/AppIcon.vue'
import { serviceStatus } from '@/stores/status'
import { MAX_TEXT_LENGTH } from '@/utils/draft'

const modelName = computed(() => serviceStatus.data?.model ?? 'qwen3:8b')

const capabilities = [
  {
    icon: 'check' as const,
    tone: 'violet',
    title: 'Проверка орфографии',
    text: 'Опечатки, пропущенные буквы, повторяющиеся слова и неверный регистр.',
  },
  {
    icon: 'pen' as const,
    tone: 'teal',
    title: 'Пунктуация и пробелы',
    text: 'Запятые, тире, кавычки, лишние и недостающие пробелы вокруг знаков.',
  },
  {
    icon: 'document' as const,
    tone: 'amber',
    title: 'Структура конспекта',
    text: 'Заголовок, разделы, списки и выделение ключевых мыслей в Markdown.',
  },
  {
    icon: 'shield' as const,
    tone: 'green',
    title: 'Работа без ИИ',
    text: 'Если Ollama недоступна, включается встроенный детерминированный движок.',
  },
]

const steps = [
  {
    num: '01',
    title: 'Вставьте текст',
    text: 'До 10 000 знаков — вручную, из файла .txt/.md или перетаскиванием.',
  },
  {
    num: '02',
    title: 'Проверьте правки',
    text: 'Каждое изменение можно принять или отклонить отдельно.',
  },
  {
    num: '03',
    title: 'Соберите конспект',
    text: 'Выберите стиль и получите структуру с заголовками и списками.',
  },
  {
    num: '04',
    title: 'Сохраните результат',
    text: 'Скопируйте результат или скачайте его в формате .md/.txt.',
  },
]

const specs = computed(() => [
  { label: 'Языковая модель', value: modelName.value },
  { label: 'Альтернатива', value: 'встроенный движок без ИИ' },
  { label: 'Максимум текста', value: `${MAX_TEXT_LENGTH.toLocaleString('ru-RU')} знаков` },
  { label: 'Авторизация', value: 'не требуется' },
  { label: 'Хранение', value: 'локальная SQLite-база' },
  { label: 'Стек', value: 'FastAPI · Vue 3 · TypeScript' },
])
</script>

<template>
  <div class="about container">
    <section class="about-hero">
      <span class="eyebrow">О проекте</span>
      <h1>КонсферБек — аккуратный конспект из&nbsp;черновика</h1>
      <p class="about-lead">
        Учебный full-stack проект для работы с русским текстом: проверка орфографии и пунктуации,
        подтверждение правок и автоматическая сборка конспекта. Сервис работает локально, без
        регистрации и без отправки данных в облако.
      </p>
      <div class="about-badges">
        <span class="chip chip--brand">
          <AppIcon name="sparkles" :size="13" />
          {{ modelName }}
        </span>
        <span class="chip chip--green">
          <AppIcon name="shield" :size="13" />
          Приватно по умолчанию
        </span>
        <span class="chip chip--outline">
          <AppIcon name="cpu" :size="13" />
          Работает офлайн
        </span>
      </div>
    </section>

    <section class="about-section">
      <header class="section-head">
        <h2>Что умеет сервис</h2>
        <p>Четыре направления, которые закрывают базовый сценарий работы с конспектом.</p>
      </header>
      <div class="cap-grid">
        <article v-for="item in capabilities" :key="item.title" class="cap-card">
          <span class="cap-icon" :class="`cap-icon--${item.tone}`">
            <AppIcon :name="item.icon" :size="18" />
          </span>
          <h3>{{ item.title }}</h3>
          <p>{{ item.text }}</p>
        </article>
      </div>
    </section>

    <section class="about-section">
      <header class="section-head">
        <h2>Как это работает</h2>
        <p>От черновика до готового Markdown-конспекта — четыре шага.</p>
      </header>
      <div class="steps-grid">
        <article v-for="step in steps" :key="step.num" class="step-card">
          <span class="step-num">{{ step.num }}</span>
          <h3>{{ step.title }}</h3>
          <p>{{ step.text }}</p>
        </article>
      </div>
    </section>

    <section class="about-section about-section--split">
      <div class="info-panel">
        <h2>Технические характеристики</h2>
        <dl class="spec-list">
          <div v-for="spec in specs" :key="spec.label" class="spec-row">
            <dt>{{ spec.label }}</dt>
            <dd>{{ spec.value }}</dd>
          </div>
        </dl>
      </div>

      <div class="info-panel info-panel--privacy">
        <span class="privacy-icon"><AppIcon name="shield" :size="22" /></span>
        <h2>Данные остаются у вас</h2>
        <p>
          Текст обрабатывается на вашем компьютере. Языковая модель запускается через Ollama.
          Готовый результат можно скопировать или скачать на компьютер.
        </p>
        <ul class="privacy-list">
          <li><AppIcon name="check" :size="14" /> Нет облачных запросов к тексту</li>
          <li><AppIcon name="check" :size="14" /> Нет аккаунтов и токенов</li>
          <li><AppIcon name="check" :size="14" /> Результат можно скачать на компьютер</li>
        </ul>
      </div>
    </section>

    <section class="about-section">
      <div class="fallback-panel">
        <div class="fallback-copy">
          <span class="fallback-icon"><AppIcon name="cpu" :size="20" /></span>
          <div>
            <h3>Работает даже без языковой модели</h3>
            <p>
              Если Ollama не запущена или модель ещё не загружена, сервер автоматически переходит на
              встроенный движок. Функции проверки и структурирования остаются доступными — просто
              без генеративного ИИ.
            </p>
          </div>
        </div>
        <div class="fallback-commands">
          <span class="cmd-label">Включить Qwen3 8B</span>
          <code>ollama serve</code>
          <code>ollama pull qwen3:8b</code>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.about {
  padding-top: 34px;
  max-width: 1080px;
}

.about-hero {
  padding-bottom: 30px;
  border-bottom: 1px solid var(--border);
}

.eyebrow {
  display: block;
  margin-bottom: 8px;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--muted-2);
}

.about-hero h1 {
  max-width: 760px;
  font-size: clamp(28px, 4vw, 42px);
  font-weight: 720;
  letter-spacing: -0.035em;
  line-height: 1.12;
}

.about-lead {
  max-width: 680px;
  margin-top: 14px;
  font-size: 15px;
  line-height: 1.65;
  color: var(--muted);
}

.about-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 18px;
}

.about-section {
  padding-top: 34px;
}

.section-head {
  margin-bottom: 18px;
}

.section-head h2 {
  font-size: 21px;
  font-weight: 680;
}

.section-head p {
  margin-top: 5px;
  font-size: 13px;
  color: var(--muted);
}

.cap-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 12px;
}

.cap-card {
  padding: 17px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--surface);
  box-shadow: var(--shadow-xs);
}

.cap-icon {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 11px;
  margin-bottom: 11px;
}

.cap-icon--violet {
  background: var(--brand-soft);
  color: var(--brand-strong);
}
.cap-icon--teal {
  background: #e4f7f5;
  color: #0b7c78;
}
.cap-icon--amber {
  background: var(--amber-soft);
  color: var(--amber);
}
.cap-icon--green {
  background: var(--green-soft);
  color: var(--green);
}

.cap-card h3 {
  font-size: 14.5px;
  font-weight: 650;
}

.cap-card p {
  margin-top: 5px;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--muted);
}

.steps-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 12px;
}

.step-card {
  position: relative;
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: linear-gradient(180deg, #fbfbff, #ffffff);
}

.step-num {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: var(--brand);
  margin-bottom: 9px;
}

.step-card h3 {
  font-size: 14px;
  font-weight: 650;
}

.step-card p {
  margin-top: 4px;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--muted);
}

.about-section--split {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.info-panel {
  padding: 20px;
  border: 1px solid var(--border);
  border-radius: 18px;
  background: var(--surface);
  box-shadow: var(--shadow-xs);
}

.info-panel h2 {
  font-size: 17px;
  font-weight: 650;
  margin-bottom: 14px;
}

.spec-list {
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin: 0;
}

.spec-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  padding: 9px 0;
  border-bottom: 1px solid var(--border);
}

.spec-row:last-child {
  border-bottom: 0;
}

.spec-row dt {
  font-size: 12.5px;
  color: var(--muted);
}

.spec-row dd {
  margin: 0;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink-soft);
  text-align: right;
}

.info-panel--privacy {
  background: linear-gradient(170deg, #f7f7ff, #ffffff 62%);
  border-color: var(--brand-line);
}

.privacy-icon {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: var(--brand-soft);
  color: var(--brand-strong);
  margin-bottom: 12px;
}

.info-panel--privacy p {
  font-size: 13px;
  line-height: 1.6;
  color: var(--muted);
}

.info-panel--privacy code {
  font-family: var(--font-mono);
  font-size: 11.5px;
  padding: 1px 5px;
  border-radius: 5px;
  background: #eef0f8;
  color: #4b3bb3;
}

.privacy-list {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin: 14px 0 0;
  padding: 0;
  list-style: none;
}

.privacy-list li {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12.5px;
  color: var(--ink-soft);
}

.privacy-list :deep(svg) {
  color: var(--green);
  flex: none;
}

.fallback-panel {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  flex-wrap: wrap;
  padding: 22px;
  border-radius: 18px;
  border: 1px solid var(--border);
  background:
    radial-gradient(120% 160% at 100% 0%, rgba(123, 92, 245, 0.09), transparent 55%), var(--surface);
}

.fallback-copy {
  display: flex;
  gap: 13px;
  max-width: 560px;
}

.fallback-icon {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: var(--surface-muted);
  color: var(--ink-soft);
  flex: none;
}

.fallback-copy h3 {
  font-size: 15px;
  font-weight: 650;
}

.fallback-copy p {
  margin-top: 4px;
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--muted);
}

.fallback-commands {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: none;
}

.cmd-label {
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted-2);
  margin-bottom: 2px;
}

.fallback-commands code {
  font-family: var(--font-mono);
  font-size: 12px;
  padding: 6px 11px;
  border-radius: 8px;
  background: #1d2033;
  color: #dfe3ff;
}

@media (max-width: 760px) {
  .about-section--split {
    grid-template-columns: 1fr;
  }

  .fallback-panel {
    align-items: flex-start;
  }
}
</style>
