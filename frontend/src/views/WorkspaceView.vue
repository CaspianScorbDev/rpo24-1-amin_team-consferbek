<script setup lang="ts">
import { computed } from 'vue'

import AppIcon from '@/components/AppIcon.vue'
import ResultPanel from '@/components/ResultPanel.vue'
import TextEditor from '@/components/TextEditor.vue'
import { serviceStatus } from '@/stores/status'
import { hasResult, workspace } from '@/stores/workspace'

const statusChip = computed(() => {
  if (serviceStatus.error) {
    return { tone: 'red', label: 'Сервер офлайн', icon: 'alert' as const }
  }
  if (serviceStatus.data?.ollama_available) {
    return { tone: 'green', label: serviceStatus.data.model + ' готова', icon: 'sparkles' as const }
  }
  return { tone: 'amber', label: 'Встроенный движок', icon: 'shield' as const }
})

const stageLabel = computed(() => {
  if (workspace.busy) return workspace.stage || 'Обработка'
  if (hasResult.value) return 'Результат готов'
  return 'Готов к работе'
})
</script>

<template>
  <div class="workspace container">
    <section class="hero">
      <div class="hero-copy">
        <span class="hero-eyebrow">
          <span class="pulse-dot" aria-hidden="true"></span>
          Локальная обработка русского текста
        </span>
        <h1>
          Чистый текст и&nbsp;готовый конспект
          <span class="hero-accent">за&nbsp;два шага</span>
        </h1>
        <p class="hero-lead">
          Проверьте орфографию и пунктуацию, примите нужные правки и соберите
          структурированный конспект. Всё работает без регистрации и без облака.
        </p>
        <div class="hero-badges">
          <span class="chip" :class="`chip--${statusChip.tone}`">
            <AppIcon :name="statusChip.icon" :size="13" />
            {{ statusChip.label }}
          </span>
          <span class="chip chip--outline">
            <AppIcon name="shield" :size="13" />
            Данные остаются у вас
          </span>
          <span class="chip chip--outline">
            <AppIcon name="document" :size="13" />
            До 10 000 знаков
          </span>
        </div>
      </div>

      <div class="hero-side" aria-hidden="true">
        <div class="hero-card">
          <div class="hero-card-head">
            <span class="hero-dot"></span>
            <span class="hero-dot"></span>
            <span class="hero-dot"></span>
            <span class="hero-card-title">Конспект</span>
          </div>
          <div class="hero-card-body">
            <span class="hero-line hero-line--title"></span>
            <span class="hero-line hero-line--90"></span>
            <span class="hero-line hero-line--76"></span>
            <span class="hero-line hero-line--84"></span>
            <span class="hero-line hero-line--54"></span>
            <div class="hero-check">
              <AppIcon name="check" :size="13" :stroke-width="2.6" />
              <span>Проверено</span>
            </div>
          </div>
        </div>
        <span class="hero-orb hero-orb--one"></span>
        <span class="hero-orb hero-orb--two"></span>
      </div>
    </section>

    <div class="workspace-bar">
      <div class="bar-state">
        <span class="state-dot" :class="{ 'is-busy': workspace.busy }"></span>
        <span>{{ stageLabel }}</span>
        <span v-if="workspace.busy" class="bar-elapsed">{{ workspace.elapsed }} с</span>
      </div>
      <div class="bar-hint">
        <AppIcon name="bulb" :size="14" />
        Совет: сначала проверьте текст, затем соберите конспект из исправленного варианта.
      </div>
    </div>

    <div class="workspace-grid">
      <TextEditor />
      <ResultPanel />
    </div>
  </div>
</template>

<style scoped>
.workspace {
  padding-top: 26px;
}

/* ---------- Hero ---------- */

.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(0, 0.65fr);
  align-items: center;
  gap: 28px;
  padding: 8px 4px 26px;
}

.hero-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 12px 5px 9px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: rgba(255, 255, 255, 0.72);
  font-size: 11.5px;
  font-weight: 600;
  color: var(--muted);
}

.pulse-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--green);
  box-shadow: 0 0 0 3px rgba(20, 163, 95, 0.15);
  animation: heroPulse 2.4s ease-in-out infinite;
}

@keyframes heroPulse {
  50% {
    box-shadow: 0 0 0 6px rgba(20, 163, 95, 0.06);
  }
}

.hero h1 {
  margin-top: 14px;
  font-size: clamp(30px, 4.1vw, 46px);
  font-weight: 720;
  letter-spacing: -0.035em;
  line-height: 1.1;
  color: var(--ink);
}

.hero-accent {
  position: relative;
  white-space: nowrap;
  background: linear-gradient(100deg, #5a5bd6 10%, #7b5cf5 55%, #0f9f9a 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.hero-lead {
  max-width: 600px;
  margin-top: 14px;
  font-size: 15px;
  line-height: 1.62;
  color: var(--muted);
}

.hero-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 18px;
}

/* ---------- Hero card ---------- */

.hero-side {
  position: relative;
  display: flex;
  justify-content: center;
  min-height: 190px;
}

.hero-card {
  position: relative;
  width: min(250px, 100%);
  padding: 0 0 16px;
  border-radius: 18px;
  border: 1px solid #e6e3f6;
  background: linear-gradient(180deg, #ffffff, #fbfaff);
  box-shadow:
    0 26px 50px -30px rgba(60, 52, 140, 0.45),
    0 2px 6px rgba(20, 24, 50, 0.04);
  transform: rotate(-2.2deg);
  z-index: 2;
}

.hero-card-head {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 11px 14px;
  border-bottom: 1px solid #efeef8;
}

.hero-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #dcdbf1;
}

.hero-card-title {
  margin-left: 6px;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #9d9ac0;
}

.hero-card-body {
  padding: 15px 16px 0;
}

.hero-line {
  display: block;
  height: 6px;
  border-radius: 99px;
  background: #ecedf6;
  margin-bottom: 8px;
}

.hero-line--title {
  width: 58%;
  height: 9px;
  background: #d9d8f4;
  margin-bottom: 13px;
}

.hero-line--90 { width: 90%; }
.hero-line--76 { width: 76%; }
.hero-line--84 { width: 84%; }
.hero-line--54 { width: 54%; }

.hero-check {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: 10px;
  padding: 3px 9px 3px 6px;
  border-radius: 99px;
  background: var(--green-soft);
  color: #0c7c49;
  font-size: 10.5px;
  font-weight: 700;
}

.hero-orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(34px);
}

.hero-orb--one {
  width: 150px;
  height: 150px;
  top: -14px;
  right: 8%;
  background: rgba(123, 92, 245, 0.25);
}

.hero-orb--two {
  width: 120px;
  height: 120px;
  bottom: 6px;
  left: 12%;
  background: rgba(15, 159, 154, 0.18);
}

/* ---------- Status bar ---------- */

.workspace-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 9px 14px;
  margin-bottom: 16px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.6);
  font-size: 12px;
  color: var(--muted);
}

.bar-state {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: var(--ink-soft);
  white-space: nowrap;
}

.state-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--green);
}

.state-dot.is-busy {
  background: var(--brand);
  animation: heroPulse 1.5s ease-in-out infinite;
}

.bar-elapsed {
  color: var(--brand-strong);
}

.bar-hint {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--muted-2);
  min-width: 0;
}

.bar-hint :deep(svg) {
  flex: none;
}

/* ---------- Grid ---------- */

.workspace-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.04fr) minmax(0, 0.96fr);
  gap: 18px;
  align-items: start;
}

@media (max-width: 1100px) {
  .workspace-grid {
    grid-template-columns: 1fr;
  }

  .hero {
    grid-template-columns: 1fr;
    gap: 18px;
  }

  .hero-side {
    display: none;
  }
}

@media (max-width: 640px) {
  .workspace {
    padding-top: 18px;
  }

  .workspace-bar {
    flex-direction: column;
    align-items: flex-start;
    gap: 5px;
  }
}
</style>
