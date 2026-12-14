<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'

import AppIcon from '@/components/AppIcon.vue'
import { loadStatus, serviceStatus } from '@/stores/status'

const open = ref(false)
const root = ref<HTMLElement | null>(null)

const data = computed(() => serviceStatus.data)

const shortModel = computed(() => {
  const model = data.value?.model ?? ''
  return model.replace(':latest', '') || 'Qwen3'
})

const state = computed(() => {
  if (serviceStatus.error) {
    return { tone: 'offline', label: 'Сервер офлайн' }
  }
  if (serviceStatus.loading && !data.value) {
    return { tone: 'waiting', label: 'Подключение…' }
  }
  if (data.value?.ollama_available) {
    return { tone: 'online', label: `${shortModel.value} · онлайн` }
  }
  return { tone: 'local', label: 'Локальный движок' }
})

const headline = computed(() => {
  if (serviceStatus.error) return 'Бэкенд не отвечает'
  if (data.value?.ollama_available) return 'Локальный ИИ готов'
  return 'Работает встроенный движок'
})

const description = computed(() => {
  if (serviceStatus.error) {
    return 'Запустите API-сервер, чтобы проверять текст и собирать конспекты.'
  }
  return data.value?.message ?? 'Проверяем доступность языковой модели…'
})

async function refresh(): Promise<void> {
  await loadStatus(true)
}

function onDocumentClick(event: MouseEvent): void {
  if (!open.value) return
  const target = event.target
  if (target instanceof Node && root.value && !root.value.contains(target)) {
    open.value = false
  }
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') open.value = false
}

onMounted(() => {
  document.addEventListener('click', onDocumentClick)
  document.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div ref="root" class="model-status">
    <button
      type="button"
      class="status-pill"
      :class="`status-pill--${state.tone}`"
      :title="description"
      :aria-expanded="open"
      @click="open = !open"
    >
      <span class="status-dot" aria-hidden="true"></span>
      <span class="status-label">{{ state.label }}</span>
      <AppIcon name="chevronDown" :size="13" class="status-chevron" />
    </button>

    <Transition name="pop">
      <div v-if="open" class="status-pop" role="dialog" aria-label="Статус локального ИИ">
        <div class="pop-head">
          <span class="pop-icon" :class="`pop-icon--${state.tone}`">
            <AppIcon :name="data?.ollama_available ? 'cpu' : 'shield'" :size="18" />
          </span>
          <div>
            <p class="pop-title">{{ headline }}</p>
            <p class="pop-sub">{{ description }}</p>
          </div>
        </div>

        <div class="pop-rows">
          <div class="pop-row">
            <span>Модель</span>
            <strong class="mono">{{ shortModel }}</strong>
          </div>
          <div class="pop-row">
            <span>Ollama</span>
            <strong :class="data?.ollama_available ? 'ok' : 'warn'">
              {{ data?.ollama_available ? 'доступна' : 'не найдена' }}
            </strong>
          </div>
          <div class="pop-row">
            <span>Движок по умолчанию</span>
            <strong>{{ data?.engine === 'llm' ? 'языковая модель' : 'встроенный' }}</strong>
          </div>
          <div class="pop-row">
            <span>Авторизация</span>
            <strong class="ok">не требуется</strong>
          </div>
        </div>

        <div v-if="!data?.ollama_available" class="pop-hint">
          <p>Чтобы включить умную правку, запустите Ollama и загрузите модель:</p>
          <code>ollama serve</code>
          <code>ollama pull qwen3:8b</code>
        </div>

        <button type="button" class="btn btn--secondary btn--sm btn--block" @click="refresh">
          <span v-if="serviceStatus.loading" class="spinner"></span>
          <AppIcon v-else name="refresh" :size="15" />
          Проверить снова
        </button>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.model-status {
  position: relative;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  height: 34px;
  padding: 0 11px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: rgba(255, 255, 255, 0.8);
  color: var(--ink-soft);
  font-size: 12.5px;
  font-weight: 600;
  transition:
    border-color 0.18s ease,
    background-color 0.18s ease;
}

.status-pill:hover {
  border-color: var(--border-strong);
  background: var(--surface);
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex: none;
  background: var(--muted-2);
}

.status-pill--online .status-dot {
  background: var(--green);
  box-shadow: 0 0 0 3px rgba(20, 163, 95, 0.14);
}

.status-pill--local .status-dot {
  background: var(--amber);
  box-shadow: 0 0 0 3px rgba(217, 119, 6, 0.13);
}

.status-pill--offline .status-dot {
  background: var(--red);
  box-shadow: 0 0 0 3px rgba(221, 75, 82, 0.13);
}

.status-pill--waiting .status-dot {
  background: var(--muted-2);
  animation: pulse 1.4s ease-in-out infinite;
}

@keyframes pulse {
  50% {
    opacity: 0.35;
  }
}

.status-chevron {
  color: var(--muted-2);
}

.status-pop {
  position: absolute;
  top: calc(100% + 10px);
  right: 0;
  width: 332px;
  padding: 16px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-lg);
  z-index: 60;
}

.pop-head {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  padding-bottom: 13px;
  border-bottom: 1px solid var(--border);
}

.pop-icon {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 11px;
  flex: none;
  background: var(--brand-soft);
  color: var(--brand-strong);
}

.pop-icon--online {
  background: var(--green-soft);
  color: var(--green);
}

.pop-icon--local {
  background: var(--amber-soft);
  color: var(--amber);
}

.pop-icon--offline {
  background: var(--red-soft);
  color: var(--red);
}

.pop-title {
  font-size: 14px;
  font-weight: 700;
  letter-spacing: -0.01em;
}

.pop-sub {
  margin-top: 3px;
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.45;
}

.pop-rows {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 0;
}

.pop-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 14px;
  font-size: 12.5px;
  color: var(--muted);
}

.pop-row strong {
  color: var(--ink-soft);
  font-weight: 600;
  text-align: right;
}

.pop-row .ok {
  color: var(--green);
}

.pop-row .warn {
  color: var(--amber);
}

.pop-hint {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 10px 12px;
  margin-bottom: 12px;
  border-radius: 10px;
  background: var(--amber-soft);
  color: #8a5307;
  font-size: 12px;
  line-height: 1.45;
}

.pop-hint p {
  margin-bottom: 2px;
}

.pop-hint code {
  font-family: var(--font-mono);
  font-size: 11.5px;
  background: rgba(255, 255, 255, 0.65);
  border-radius: 5px;
  padding: 3px 6px;
  width: fit-content;
}

.pop-enter-active,
.pop-leave-active {
  transition:
    opacity 0.14s ease,
    transform 0.14s ease;
}

.pop-enter-from,
.pop-leave-to {
  opacity: 0;
  transform: translateY(-4px) scale(0.985);
}

@media (max-width: 640px) {
  .status-pop {
    left: 0;
    right: auto;
    width: min(332px, calc(100vw - 48px));
  }
}
</style>
