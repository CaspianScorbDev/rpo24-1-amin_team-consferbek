<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import AppIcon from '@/components/AppIcon.vue'
import { api, errorMessage } from '@/api/client'
import { useToast } from '@/composables/useToast'
import { loadDocument } from '@/stores/workspace'
import type { DocumentDetail, DocumentSummary } from '@/types'
import { formatDate, truncate } from '@/utils/text'

const router = useRouter()
const toast = useToast()

const documents = ref<DocumentSummary[]>([])
const loading = ref(true)
const error = ref('')
const total = ref(0)
const loadingMore = ref(false)
const query = ref('')
const filter = ref<'all' | 'note' | 'check'>('all')
const busyId = ref<number | null>(null)

const filtered = computed(() => {
  const needle = query.value.trim().toLowerCase()
  return documents.value.filter((doc) => {
    if (filter.value !== 'all' && doc.kind !== filter.value) return false
    if (!needle) return true
    return (
      doc.title.toLowerCase().includes(needle) ||
      doc.preview.toLowerCase().includes(needle)
    )
  })
})

const counts = computed(() => ({
  all: documents.value.length,
  note: documents.value.filter((doc) => doc.kind === 'note').length,
  check: documents.value.filter((doc) => doc.kind === 'check').length,
}))

async function load(): Promise<void> {
  if (loadingMore.value) return
  loading.value = true
  error.value = ''
  try {
    const result = await api.listDocuments(200)
    documents.value = result.items
    total.value = result.total
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    loading.value = false
  }
}

async function loadMore(): Promise<void> {
  if (loading.value || loadingMore.value) return
  loadingMore.value = true
  try {
    const result = await api.listDocuments(200, documents.value.length)
    documents.value.push(...result.items)
    total.value = result.total
  } catch (err) {
    toast.error('Не удалось загрузить документы', errorMessage(err))
  } finally {
    loadingMore.value = false
  }
}

async function open(document: DocumentSummary): Promise<void> {
  if (busyId.value || loadingMore.value) return
  busyId.value = document.id
  try {
    const detail: DocumentDetail = await api.getDocument(document.id)
    loadDocument(detail)
    await router.push('/')
    toast.success('Документ открыт', `«${detail.title}» загружен в редактор.`)
  } catch (err) {
    toast.error('Не удалось открыть документ', errorMessage(err))
  } finally {
    busyId.value = null
  }
}

async function remove(document: DocumentSummary): Promise<void> {
  if (busyId.value || loadingMore.value) return
  if (!window.confirm(`Удалить «${document.title}»? Действие необратимо.`)) return
  busyId.value = document.id
  try {
    await api.deleteDocument(document.id)
    documents.value = documents.value.filter((doc) => doc.id !== document.id)
    total.value -= 1
    toast.success('Удалено', `Документ «${document.title}» удалён из истории.`)
  } catch (err) {
    toast.error('Не удалось удалить', errorMessage(err))
  } finally {
    busyId.value = null
  }
}

onMounted(load)
</script>

<template>
  <div class="history container">
    <header class="history-head">
      <div>
        <span class="eyebrow">Архив</span>
        <h1>История документов</h1>
        <p>Сохранённые конспекты и проверенные тексты. Всё хранится локально.</p>
      </div>
      <div class="head-actions">
        <button type="button" class="btn btn--secondary" :disabled="loading || loadingMore" @click="load">
          <span v-if="loading" class="spinner"></span>
          <AppIcon v-else name="refresh" :size="16" />
          Обновить
        </button>
        <RouterLink to="/" class="btn btn--primary">
          <AppIcon name="pen" :size="16" />
          Новый конспект
        </RouterLink>
      </div>
    </header>

    <div class="history-tools">
      <div class="search-field">
        <AppIcon name="search" :size="17" />
        <input
          v-model="query"
          class="search-input"
          type="search"
          placeholder="Поиск по заголовку или тексту…"
          aria-label="Поиск по истории"
        />
      </div>
      <div class="segmented filter-segmented" role="group" aria-label="Фильтр по типу">
        <button
          type="button"
          class="segment"
          :class="{ 'is-active': filter === 'all' }"
          @click="filter = 'all'"
        >
          Все <span class="seg-count">{{ counts.all }}</span>
        </button>
        <button
          type="button"
          class="segment"
          :class="{ 'is-active': filter === 'note' }"
          @click="filter = 'note'"
        >
          Конспекты <span class="seg-count">{{ counts.note }}</span>
        </button>
        <button
          type="button"
          class="segment"
          :class="{ 'is-active': filter === 'check' }"
          @click="filter = 'check'"
        >
          Проверки <span class="seg-count">{{ counts.check }}</span>
        </button>
      </div>
    </div>

    <div v-if="error" class="state-box state-box--error">
      <AppIcon name="alert" :size="20" />
      <div>
        <strong>Не удалось загрузить историю</strong>
        <p>{{ error }}</p>
      </div>
      <button type="button" class="btn btn--secondary btn--sm" @click="load">Повторить</button>
    </div>

    <div v-else-if="loading" class="history-grid">
      <div v-for="index in 4" :key="index" class="doc-card doc-card--skeleton">
        <span class="skeleton skeleton-title"></span>
        <span class="skeleton skeleton-line"></span>
        <span class="skeleton skeleton-line skeleton-line--short"></span>
      </div>
    </div>

    <div v-else-if="!filtered.length" class="state-box state-box--empty">
      <span class="empty-icon"><AppIcon name="history" :size="26" /></span>
      <strong>{{ documents.length ? 'Ничего не найдено' : 'История пока пуста' }}</strong>
      <p v-if="documents.length">Попробуйте изменить запрос или фильтр.</p>
      <p v-else>Сохраните первый результат в редакторе — он появится здесь.</p>
      <RouterLink v-if="!documents.length" to="/" class="btn btn--primary btn--sm">
        <AppIcon name="wand" :size="15" />
        Перейти в редактор
      </RouterLink>
    </div>

    <div v-else class="history-grid">
      <article
        v-for="document in filtered"
        :key="document.id"
        class="doc-card"
        :class="{ 'is-busy': busyId === document.id }"
      >
        <header class="doc-head">
          <span class="doc-kind" :class="`doc-kind--${document.kind}`">
            <AppIcon :name="document.kind === 'note' ? 'document' : 'check'" :size="13" />
            {{ document.kind === 'note' ? 'Конспект' : 'Проверка' }}
          </span>
          <div class="doc-actions">
            <button
              type="button"
              class="icon-btn icon-btn--sm"
              title="Открыть"
              :disabled="busyId === document.id"
              @click="open(document)"
            >
              <AppIcon name="external" :size="15" />
            </button>
            <button
              type="button"
              class="icon-btn icon-btn--sm icon-btn--danger"
              title="Удалить"
              :disabled="busyId === document.id"
              @click="remove(document)"
            >
              <AppIcon name="trash" :size="15" />
            </button>
          </div>
        </header>

        <button type="button" class="doc-body" @click="open(document)">
          <h2 class="doc-title">{{ document.title }}</h2>
          <p class="doc-preview">{{ truncate(document.preview, 170) }}</p>
        </button>

        <footer class="doc-foot">
          <span class="doc-date">
            <AppIcon name="clock" :size="13" />
            {{ formatDate(document.created_at) }}
          </span>
          <span v-if="document.engine" class="doc-engine mono">
            {{ document.engine }}
          </span>
        </footer>
      </article>
    </div>
    <div v-if="!loading && !error && documents.length < total" class="history-pagination">
      <p>Загружено {{ documents.length }} из {{ total }}. Поиск и фильтры — по загруженным документам.</p>
      <button type="button" class="btn btn--secondary" :disabled="loadingMore || Boolean(busyId)" @click="loadMore">
        {{ loadingMore ? 'Загружаем…' : 'Загрузить ещё' }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.history-pagination {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin-top: 20px;
  font-size: 13px;
  color: var(--muted);
}

.history {
  padding-top: 30px;
}

.history-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 18px;
  flex-wrap: wrap;
  margin-bottom: 22px;
}

.eyebrow {
  display: block;
  margin-bottom: 5px;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.15em;
  text-transform: uppercase;
  color: var(--muted-2);
}

.history-head h1 {
  font-size: clamp(24px, 3vw, 32px);
  font-weight: 700;
  letter-spacing: -0.03em;
}

.history-head p {
  margin-top: 6px;
  max-width: 520px;
  font-size: 13.5px;
  color: var(--muted);
}

.head-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.history-tools {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 18px;
}

.search-field {
  display: flex;
  align-items: center;
  gap: 9px;
  flex: 1;
  min-width: 240px;
  max-width: 420px;
  padding: 0 13px;
  height: 42px;
  border: 1px solid var(--border-strong);
  border-radius: 12px;
  background: var(--surface);
  color: var(--muted-2);
  transition:
    border-color 0.18s ease,
    box-shadow 0.18s ease;
}

.search-field:focus-within {
  border-color: #b7b8f2;
  box-shadow: 0 0 0 4px rgba(90, 91, 214, 0.1);
}

.search-input {
  flex: 1;
  min-width: 0;
  border: 0;
  background: transparent;
  font-size: 14px;
  color: var(--ink);
}

.search-input:focus {
  outline: none;
}

.search-input::placeholder {
  color: var(--muted-2);
}

.seg-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  margin-left: 3px;
  border-radius: 99px;
  background: rgba(90, 91, 214, 0.12);
  font-size: 10.5px;
  font-weight: 700;
}

.history-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 14px;
}

.doc-card {
  display: flex;
  flex-direction: column;
  padding: 15px 16px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
  transition:
    border-color 0.18s ease,
    box-shadow 0.18s ease,
    transform 0.18s ease;
}

.doc-card:hover {
  border-color: #d3d7e6;
  box-shadow: var(--shadow-md);
  transform: translateY(-1px);
}

.doc-card.is-busy {
  opacity: 0.65;
  pointer-events: none;
}

.doc-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}

.doc-kind {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.doc-kind--note {
  background: var(--brand-soft);
  color: var(--brand-strong);
}

.doc-kind--check {
  background: #e4f7f5;
  color: #0b7c78;
}

.doc-actions {
  display: flex;
  gap: 2px;
}

.icon-btn--sm {
  width: 30px;
  height: 30px;
  border-radius: 8px;
}

.icon-btn--danger:hover:not(:disabled) {
  background: var(--red-soft);
  color: var(--red);
}

.doc-body {
  display: block;
  width: 100%;
  text-align: left;
  padding: 0;
}

.doc-title {
  font-size: 15px;
  font-weight: 650;
  letter-spacing: -0.01em;
  color: var(--ink);
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.doc-preview {
  margin-top: 6px;
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.doc-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 13px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
  font-size: 11px;
  color: var(--muted-2);
}

.doc-date {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.doc-engine {
  max-width: 45%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 10.5px;
}

.doc-card--skeleton {
  gap: 9px;
  min-height: 150px;
}

.skeleton-title {
  display: block;
  width: 60%;
  height: 14px;
}

.skeleton-line {
  display: block;
  width: 100%;
  height: 9px;
}

.skeleton-line--short {
  width: 70%;
}

.state-box {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 18px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--surface);
}

.state-box--error {
  border-color: #f3cfd1;
  background: #fefafa;
  color: #a93239;
}

.state-box--error p {
  margin-top: 2px;
  font-size: 12.5px;
  color: #b06a6e;
}

.state-box--error .btn {
  margin-left: auto;
}

.state-box--empty {
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 46px 20px;
}

.state-box--empty strong {
  font-size: 15px;
  margin-top: 12px;
}

.state-box--empty p {
  margin-top: 4px;
  font-size: 12.5px;
  color: var(--muted);
}

.state-box--empty .btn {
  margin-top: 14px;
}

.empty-icon {
  display: grid;
  place-items: center;
  width: 56px;
  height: 56px;
  border-radius: 16px;
  background: var(--brand-soft);
  color: var(--brand);
}

@media (max-width: 640px) {
  .history-head {
    align-items: flex-start;
  }

  .head-actions {
    width: 100%;
  }

  .head-actions .btn {
    flex: 1;
  }

  .filter-segmented {
    width: 100%;
  }

  .filter-segmented .segment {
    flex: 1;
    padding-inline: 8px;
  }

  .history-grid {
    grid-template-columns: 1fr;
  }
}
</style>
