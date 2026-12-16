<script setup lang="ts">
import { ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import AppIcon from '@/components/AppIcon.vue'
import ModelStatus from '@/components/ModelStatus.vue'

const route = useRoute()
const menuOpen = ref(false)

watch(
  () => route.fullPath,
  () => {
    menuOpen.value = false
  },
)

const links = [
  { to: '/', label: 'Редактор', icon: 'pen' as const },
  { to: '/about', label: 'О проекте', icon: 'book' as const },
]
</script>

<template>
  <header class="site-header" @keydown.esc="menuOpen = false">
    <div class="container header-inner">
      <RouterLink to="/" class="brand" aria-label="КонсферБек — на главную">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 32 32" fill="none">
            <path
              d="M9 5.5h10.2L24 10.3V25a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V7.5a2 2 0 0 1 2-2Z"
              fill="rgba(255,255,255,0.16)"
              stroke="white"
              stroke-width="1.5"
            />
            <path d="M19 5.5v5h5" stroke="white" stroke-width="1.5" stroke-linejoin="round" />
            <path
              d="M12 16.5h8M12 20h5.5"
              stroke="white"
              stroke-width="1.5"
              stroke-linecap="round"
            />
            <path
              d="M23.5 17.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2Z"
              fill="white"
            />
          </svg>
        </span>
        <span class="brand-text">
          <span class="brand-name">КонсферБек</span>
          <span class="brand-sub">AI-конспекты на русском</span>
        </span>
      </RouterLink>

      <nav class="main-nav" aria-label="Основная навигация">
        <RouterLink
          v-for="link in links"
          :key="link.to"
          :to="link.to"
          class="nav-link"
          active-class="is-active"
        >
          <AppIcon :name="link.icon" :size="16" />
          <span>{{ link.label }}</span>
        </RouterLink>
      </nav>

      <div class="header-right">
        <ModelStatus class="header-status" />
        <RouterLink v-if="route.path !== '/'" to="/" class="btn btn--primary btn--sm header-cta">
          <AppIcon name="wand" :size="16" />
          <span>К редактору</span>
        </RouterLink>
        <button
          class="icon-btn menu-toggle"
          type="button"
          :aria-expanded="menuOpen"
          :aria-label="menuOpen ? 'Закрыть меню' : 'Открыть меню'"
          @click="menuOpen = !menuOpen"
        >
          <AppIcon :name="menuOpen ? 'x' : 'menu'" :size="20" />
        </button>
      </div>
    </div>

    <Transition name="menu">
      <div v-if="menuOpen" class="mobile-menu">
        <div class="container mobile-menu-inner">
          <RouterLink
            v-for="link in links"
            :key="link.to"
            :to="link.to"
            class="mobile-link"
            active-class="is-active"
          >
            <AppIcon :name="link.icon" :size="18" />
            <span>{{ link.label }}</span>
          </RouterLink>
          <div class="mobile-status">
            <ModelStatus />
          </div>
        </div>
      </div>
    </Transition>
  </header>
</template>

<style scoped>
.site-header {
  position: sticky;
  top: 0;
  z-index: 40;
  background: rgba(247, 248, 252, 0.82);
  backdrop-filter: blur(18px) saturate(1.4);
  border-bottom: 1px solid rgba(213, 219, 232, 0.75);
}

.header-inner {
  display: flex;
  align-items: center;
  gap: 22px;
  min-height: var(--header-height, 72px);
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 11px;
  color: var(--ink);
  flex: none;
}

.brand:hover {
  color: var(--ink);
}

.brand-mark {
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border-radius: 13px;
  background: linear-gradient(145deg, #6a6cf0 0%, #5a5bd6 45%, #7c5cf5 100%);
  box-shadow:
    0 8px 18px -10px rgba(90, 91, 214, 0.85),
    inset 0 1px 0 rgba(255, 255, 255, 0.25);
}

.brand-mark svg {
  width: 27px;
  height: 27px;
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.brand-name {
  font-size: 16.5px;
  font-weight: 700;
  letter-spacing: -0.02em;
}

.brand-sub {
  font-size: 11px;
  color: var(--muted-2);
  letter-spacing: 0.01em;
}

.main-nav {
  display: flex;
  align-items: center;
  gap: 3px;
  padding: 4px;
  border-radius: 13px;
  background: rgba(255, 255, 255, 0.55);
  border: 1px solid rgba(229, 232, 240, 0.9);
}

.nav-link {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 8px 13px;
  border-radius: 9px;
  color: var(--muted);
  font-size: 13.5px;
  font-weight: 600;
  transition:
    color 0.18s ease,
    background-color 0.18s ease,
    box-shadow 0.18s ease;
}

.nav-link:hover {
  color: var(--ink);
  background: rgba(255, 255, 255, 0.75);
}

.nav-link.is-active {
  color: var(--ink);
  background: var(--surface);
  box-shadow: var(--shadow-xs);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}

.header-cta {
  min-height: 38px;
}

.menu-toggle {
  display: none;
}

.mobile-menu {
  display: none;
  border-top: 1px solid var(--border);
  background: rgba(250, 251, 254, 0.97);
  box-shadow: 0 24px 40px -30px rgba(20, 24, 50, 0.35);
}

.mobile-menu-inner {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px 0 16px;
}

.mobile-link {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 12px;
  border-radius: 11px;
  color: var(--ink-soft);
  font-weight: 600;
}

.mobile-link.is-active {
  background: var(--surface);
  color: var(--ink);
  box-shadow: var(--shadow-xs);
}

.mobile-status {
  padding: 8px 4px 0;
  border-top: 1px solid var(--border);
  margin-top: 6px;
}

.menu-enter-active,
.menu-leave-active {
  transition:
    opacity 0.16s ease,
    transform 0.16s ease;
}

.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}

@media (max-width: 980px) {
  .main-nav {
    display: none;
  }

  .menu-toggle {
    display: inline-flex;
  }

  .mobile-menu {
    display: block;
  }
}

@media (max-width: 640px) {
  .header-inner {
    gap: 12px;
    min-height: 64px;
  }

  .brand-sub {
    display: none;
  }

  .header-cta {
    display: none;
  }

  .header-status {
    display: none;
  }

  .brand-mark {
    width: 36px;
    height: 36px;
    border-radius: 11px;
  }
}
</style>
