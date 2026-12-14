<script setup lang="ts">
import { computed } from 'vue'

import { renderMarkdown } from '@/utils/markdown'

const props = withDefaults(
  defineProps<{
    markdown: string
    hideTitle?: boolean
  }>(),
  {
    hideTitle: true,
  },
)

const html = computed(() => renderMarkdown(props.markdown))
</script>

<template>
  <div class="markdown" :class="{ 'hide-title': hideTitle }" v-html="html"></div>
</template>

<style scoped>
.markdown {
  color: #252a3d;
  font-family: var(--font-serif);
  font-size: 16.5px;
  line-height: 1.74;
  overflow-wrap: anywhere;
}

.markdown :deep(> h1:first-child) {
  margin-top: 0;
}

.hide-title :deep(> h1:first-child) {
  display: none;
}

.markdown :deep(h1),
.markdown :deep(h2),
.markdown :deep(h3),
.markdown :deep(h4) {
  font-family: var(--font-sans);
  color: var(--ink);
  letter-spacing: -0.02em;
  line-height: 1.28;
}

.markdown :deep(h1) {
  font-size: 26px;
  margin: 0 0 14px;
}

.markdown :deep(h2) {
  font-size: 18px;
  margin: 30px 0 10px;
  padding-bottom: 7px;
  border-bottom: 1px solid #eef0f6;
}

.markdown :deep(h3) {
  font-size: 16px;
  margin: 20px 0 8px;
}

.markdown :deep(h4) {
  font-size: 15px;
  margin: 16px 0 6px;
}

.markdown :deep(h2:first-of-type) {
  margin-top: 4px;
}

.markdown :deep(p) {
  margin: 0 0 12px;
}

.markdown :deep(ul),
.markdown :deep(ol) {
  margin: 0 0 14px;
  padding-left: 22px;
}

.markdown :deep(li) {
  margin: 5px 0;
  padding-left: 3px;
}

.markdown :deep(li::marker) {
  color: #8f95ad;
}

.markdown :deep(strong) {
  color: #141827;
  font-weight: 650;
}

.markdown :deep(em) {
  color: #3d4358;
}

.markdown :deep(blockquote) {
  margin: 14px 0;
  padding: 8px 16px;
  border-left: 3px solid var(--brand-line);
  background: #fafaff;
  border-radius: 0 8px 8px 0;
  color: #555d75;
  font-style: italic;
}

.markdown :deep(code) {
  padding: 1px 5px;
  border-radius: 5px;
  background: #f1f3f9;
  color: #4b3bb3;
  font-family: var(--font-mono);
  font-size: 0.86em;
}

.markdown :deep(pre) {
  margin: 14px 0;
  padding: 14px 16px;
  overflow-x: auto;
  border-radius: 10px;
  background: #1d2033;
  color: #eef1ff;
}

.markdown :deep(pre code) {
  background: transparent;
  color: inherit;
  padding: 0;
}

.markdown :deep(a) {
  color: var(--brand-strong);
  text-decoration: underline;
  text-decoration-color: rgba(90, 91, 214, 0.35);
  text-underline-offset: 2px;
}

.markdown :deep(hr) {
  height: 1px;
  border: 0;
  margin: 22px 0;
  background: var(--border);
}
</style>
