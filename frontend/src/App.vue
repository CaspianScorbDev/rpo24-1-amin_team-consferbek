<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { RouterView } from 'vue-router'

import AppHeader from '@/components/AppHeader.vue'
import ToastStack from '@/components/ToastStack.vue'
import { loadStatus } from '@/stores/status'

let poller: number | null = null

onMounted(() => {
  void loadStatus()
  poller = window.setInterval(() => {
    void loadStatus(true)
  }, 45_000)
})

onUnmounted(() => {
  if (poller !== null) window.clearInterval(poller)
})
</script>

<template>
  <div class="app-shell">
    <div class="app-bg" aria-hidden="true">
      <span class="blob blob--one"></span>
      <span class="blob blob--two"></span>
      <span class="grid-fade"></span>
    </div>

    <AppHeader />

    <main class="app-main">
      <RouterView v-slot="{ Component }">
        <Transition name="page" mode="out-in">
          <component :is="Component" />
        </Transition>
      </RouterView>
    </main>

    <footer class="app-footer">
      <div class="container footer-inner">
        <span>КонсферБек · учебный проект</span>
        <span class="footer-dot"></span>
        <span>Работает локально, без регистрации и авторизации</span>
        <span class="footer-dot"></span>
        <span>Qwen3 8B + встроенный движок</span>
      </div>
    </footer>

    <ToastStack />
  </div>
</template>

<style scoped>
.app-shell {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  overflow-x: clip;
}

.app-bg {
  position: fixed;
  inset: 0;
  z-index: -1;
  overflow: hidden;
  pointer-events: none;
  background:
    radial-gradient(1100px 520px at 18% -8%, rgba(120, 108, 255, 0.12), transparent 70%),
    radial-gradient(900px 480px at 95% 4%, rgba(15, 159, 154, 0.09), transparent 65%),
    linear-gradient(180deg, #f7f7fc 0%, #f4f5fa 55%, #f5f6fb 100%);
}

.blob {
  position: absolute;
  border-radius: 50%;
  filter: blur(90px);
  opacity: 0.55;
}

.blob--one {
  width: 420px;
  height: 420px;
  top: -160px;
  right: 8%;
  background: rgba(127, 112, 255, 0.16);
}

.blob--two {
  width: 380px;
  height: 380px;
  top: 240px;
  left: -160px;
  background: rgba(44, 179, 170, 0.12);
}

.grid-fade {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(23, 26, 43, 0.028) 1px, transparent 1px),
    linear-gradient(90deg, rgba(23, 26, 43, 0.028) 1px, transparent 1px);
  background-size: 44px 44px;
  mask-image: radial-gradient(ellipse 80% 55% at 50% 0%, black 20%, transparent 78%);
}

.app-main {
  flex: 1;
  padding-bottom: 40px;
}

.app-footer {
  padding: 22px 0 28px;
  color: var(--muted-2);
  font-size: 12px;
}

.footer-inner {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 10px;
  text-align: center;
}

.footer-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: currentColor;
  opacity: 0.6;
}
</style>
