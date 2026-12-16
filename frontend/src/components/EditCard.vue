<script setup lang="ts">
import { computed } from 'vue'

import AppIcon from '@/components/AppIcon.vue'
import type { Edit } from '@/types'
import { visibleToken } from '@/utils/text'

const props = defineProps<{
  edit: Edit
  accepted: boolean
  index: number
}>()

const emit = defineEmits<{
  toggle: [id: number]
}>()

const before = computed(() => visibleToken(props.edit.original) || '∅')
const after = computed(() => visibleToken(props.edit.replacement) || '∅')
const hasBefore = computed(() => props.edit.original.length > 0)
const hasAfter = computed(() => props.edit.replacement.length > 0)

const typeClass = computed(() => `type-${props.edit.type}`)
</script>

<template>
  <article
    class="edit-card"
    :class="[typeClass, { 'is-accepted': accepted, 'is-rejected': !accepted }]"
  >
    <button
      type="button"
      class="edit-toggle"
      :aria-pressed="accepted"
      :aria-label="accepted ? 'Отклонить правку' : 'Принять правку'"
      @click="emit('toggle', edit.id)"
    >
      <span class="toggle-box">
        <AppIcon v-if="accepted" name="check" :size="13" :stroke-width="2.4" />
      </span>
      <span class="edit-index">{{ String(index).padStart(2, '0') }}</span>
    </button>

    <div class="edit-main">
      <div class="edit-meta">
        <span class="type-badge">{{ edit.label }}</span>
        <span class="edit-state" :class="accepted ? 'state-accepted' : 'state-rejected'">
          {{ accepted ? 'Принято' : 'Отклонено' }}
        </span>
      </div>

      <div class="diff">
        <span class="diff-side diff-old" :class="{ 'is-empty': !hasBefore }">{{ before }}</span>
        <span class="diff-arrow" aria-hidden="true">
          <AppIcon name="arrowRight" :size="14" />
        </span>
        <span class="diff-side diff-new" :class="{ 'is-empty': !hasAfter }">{{ after }}</span>
      </div>

      <p class="edit-reason">{{ edit.reason }}</p>
    </div>

    <div class="edit-actions">
      <button
        type="button"
        class="mini-btn mini-accept"
        :class="{ 'is-active': accepted }"
        :aria-pressed="accepted"
        @click="!accepted && emit('toggle', edit.id)"
      >
        <AppIcon name="check" :size="14" />
        <span>Принять</span>
      </button>
      <button
        type="button"
        class="mini-btn mini-reject"
        :class="{ 'is-active': !accepted }"
        :aria-pressed="!accepted"
        @click="accepted && emit('toggle', edit.id)"
      >
        <AppIcon name="x" :size="14" />
        <span>Отклонить</span>
      </button>
    </div>
  </article>
</template>

<style scoped>
.edit-card {
  display: flex;
  gap: 12px;
  padding: 13px 14px;
  border: 1px solid var(--border);
  border-radius: 14px;
  background: var(--surface);
  transition:
    border-color 0.18s ease,
    background-color 0.18s ease,
    opacity 0.18s ease;
}

.edit-card.is-accepted {
  border-color: #d3ddd7;
  background: linear-gradient(180deg, #fbfefc, #ffffff);
}

.edit-card.is-rejected {
  background: var(--surface-soft);
}

.edit-card.is-rejected .edit-main {
  opacity: 0.72;
}

.edit-toggle {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  padding-top: 1px;
  flex: none;
  color: var(--muted-2);
}

.toggle-box {
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  border-radius: 7px;
  border: 1.5px solid #cfd5e2;
  background: #fff;
  color: transparent;
  transition:
    background-color 0.16s ease,
    border-color 0.16s ease,
    color 0.16s ease;
}

.is-accepted .toggle-box {
  background: var(--green);
  border-color: var(--green);
  color: #fff;
}

.edit-index {
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.edit-main {
  flex: 1;
  min-width: 0;
  transition: opacity 0.18s ease;
}

.edit-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 7px;
}

.type-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.02em;
  background: var(--surface-muted);
  color: var(--muted);
}

.type-spelling .type-badge {
  background: #f3ecff;
  color: #6b3bc4;
}

.type-punctuation .type-badge {
  background: #e8f3ff;
  color: #1d6db3;
}

.type-spacing .type-badge {
  background: #eaf7f2;
  color: #13795b;
}

.type-case .type-badge {
  background: #fff1e8;
  color: #ad5a16;
}

.type-wording .type-badge {
  background: #eef1f8;
  color: #505a75;
}

.edit-state {
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.01em;
}

.state-accepted {
  color: #16895a;
}

.state-rejected {
  color: var(--muted-2);
}

.diff {
  display: flex;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 7px;
  font-family: var(--font-mono);
  font-size: 12.5px;
  line-height: 1.5;
}

.diff-side {
  max-width: 100%;
  padding: 3px 7px;
  border-radius: 6px;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.diff-old {
  background: var(--red-soft);
  color: #a93239;
  text-decoration: line-through;
  text-decoration-color: rgba(169, 50, 57, 0.45);
}

.diff-new {
  background: var(--green-soft);
  color: #0b7a4a;
}

.diff-side.is-empty {
  color: var(--muted-2);
  text-decoration: none;
  background: var(--surface-muted);
}

.diff-arrow {
  display: inline-flex;
  align-items: center;
  color: var(--muted-2);
  padding-top: 3px;
}

.edit-reason {
  margin-top: 6px;
  font-size: 11.5px;
  color: var(--muted-2);
}

.edit-actions {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: none;
}

.mini-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  border-radius: 7px;
  font-size: 12px;
  font-weight: 600;
  color: var(--muted-2);
  border: 1px solid transparent;
  transition:
    color 0.16s ease,
    background-color 0.16s ease,
    border-color 0.16s ease;
}

.mini-btn:hover {
  background: var(--surface-muted);
  color: var(--ink-soft);
}

.mini-accept.is-active {
  background: var(--green-soft);
  color: #0b7a4a;
  border-color: #c7e8d6;
}

.mini-reject.is-active {
  background: var(--surface-muted);
  color: var(--ink-soft);
  border-color: var(--border);
}

@media (max-width: 560px) {
  .edit-card {
    flex-wrap: wrap;
  }

  .edit-actions {
    flex-direction: row;
    width: 100%;
    padding-left: 0;
    flex-wrap: wrap;
  }

  .edit-main {
    flex-basis: calc(100% - 46px);
  }
}
.edit-meta,
.diff {
  flex-wrap: wrap;
}
.diff-side {
  max-width: 100%;
  overflow-wrap: anywhere;
}
.mini-btn {
  min-height: 32px;
}
</style>
