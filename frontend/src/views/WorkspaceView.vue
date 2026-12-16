<script setup lang="ts">
import AppIcon from '@/components/AppIcon.vue'
import ResultPanel from '@/components/ResultPanel.vue'
import TextEditor from '@/components/TextEditor.vue'
</script>

<template>
  <div class="workspace container">
    <section class="intro">
      <div>
        <h1>Из черновика <span>в конспект</span></h1>
        <p>Проверьте текст, выберите правки и скачайте готовый конспект.</p>
      </div>
      <div class="privacy"><AppIcon name="shield" :size="17" /> Обработка на компьютере</div>
    </section>
    <div class="workspace-grid">
      <TextEditor />
      <ResultPanel />
    </div>
  </div>
</template>

<style scoped>
.intro {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  padding: 28px 2px 22px;
}
h1 {
  font-size: clamp(28px, 3vw, 38px);
  letter-spacing: -0.04em;
}
h1 span {
  color: var(--brand-strong);
}
.intro p {
  margin-top: 7px;
  color: var(--ink-soft);
}
.privacy {
  display: flex;
  align-items: center;
  gap: 7px;
  color: #116155;
  font-size: 13px;
  font-weight: 600;
}
.workspace-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
  align-items: start;
}
@media (max-width: 980px) {
  .workspace-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .intro {
    padding: 20px 0 16px;
  }
  .privacy {
    display: none;
  }
}
</style>
