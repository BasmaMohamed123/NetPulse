
<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const activePage = computed(() => {
  const pages: Record<string, string> = {
    '/': 'Overview',
    '/devices': 'Devices',
    '/incidents': 'Incidents',
    '/analytics': 'Analytics',
  }

  return pages[route.path] || 'Overview'
})

const navigation = [
  { name: 'Overview', path: '/', icon: '◫' },
  { name: 'Devices', path: '/devices', icon: '▣' },
  { name: 'Incidents', path: '/incidents', icon: '⚠' },
  { name: 'Analytics', path: '/analytics', icon: '▥' },
]
</script>

<template>
  <div class="app">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-icon">N</div>
        <div>
          <h2>NetPulse</h2>
          <span>NETWORK MONITORING</span>
        </div>
      </div>

      <div class="nav-label">WORKSPACE</div>

      <nav>
        <RouterLink
          v-for="item in navigation"
          :key="item.name"
          :to="item.path"
          :class="['nav-item', { active: route.path === item.path }]"
        >
          <span class="nav-icon">{{ item.icon }}</span>
          {{ item.name }}
          <span v-if="item.name === 'Incidents'" class="nav-count">2</span>
        </RouterLink>
      </nav>

      <div class="sidebar-bottom">
        <div class="connection">
          <span class="pulse"></span>
          <div>
            <strong>Monitoring Engine</strong>
            <small>Demo interface</small>
          </div>
        </div>

        <div class="profile">
          <div class="avatar">AD</div>
          <div>
            <strong>Administrator</strong>
            <small>Network Admin</small>
          </div>
          <span class="more">•••</span>
        </div>
      </div>
    </aside>

    <main class="main">
      <header class="topbar">
        <div>
          <div class="breadcrumb">
            Workspace / <span>{{ activePage }}</span>
          </div>
          <h1>{{ activePage }}</h1>
        </div>

        <div class="top-actions">
          <span class="environment">
            <span class="pulse"></span>
            Demo Environment
          </span>
          <button class="notification">♧</button>
          <div class="avatar">AD</div>
        </div>
      </header>

      <RouterView />
    </main>
  </div>
</template>

<style>
.app {
  min-height: 100vh;
  display: flex;
}

.sidebar {
  width: 245px;
  background: #10182a;
  border-right: 1px solid #202b40;
  padding: 27px 17px;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 8px 42px;
}

.brand-icon {
  width: 39px;
  height: 39px;
  display: grid;
  place-items: center;
  border-radius: 11px;
  background: #3975ed;
  font-size: 22px;
  font-weight: 800;
}

.brand h2 {
  font-size: 19px;
  margin: 0 0 4px;
}

.brand span {
  color: #8491a9;
  font-size: 8px;
  letter-spacing: 1.4px;
}

.nav-label {
  color: #697993;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 1.2px;
  padding: 0 11px 14px;
}

.sidebar nav {
  display: grid;
  gap: 7px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border: 0;
  border-radius: 7px;
  color: #9ba9bf;
  background: transparent;
  text-align: left;
  font-size: 13px;
  text-decoration: none;
}

.nav-item:hover,
.nav-item.active {
  color: white;
  background: #1d3154;
}

.nav-item.active {
  box-shadow: inset 3px 0 #5287f5;
}

.nav-icon {
  width: 20px;
  text-align: center;
  font-size: 17px;
}

.nav-count {
  margin-left: auto;
  background: #8f3d43;
  color: #fff;
  border-radius: 5px;
  padding: 3px 7px;
  font-size: 10px;
}

.sidebar-bottom {
  margin-top: auto;
}

.connection {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 13px 9px;
  background: #17243a;
  border: 1px solid #263750;
  border-radius: 9px;
  margin-bottom: 22px;
}

.pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #32c98b;
  box-shadow: 0 0 10px #32c98b;
  flex-shrink: 0;
}

.connection strong,
.profile strong {
  display: block;
  font-size: 11px;
}

.connection small,
.profile small {
  display: block;
  color: #8290a7;
  font-size: 10px;
  margin-top: 5px;
}

.profile {
  border-top: 1px solid #26334a;
  padding: 18px 4px 0;
  display: flex;
  align-items: center;
  gap: 10px;
}

.avatar {
  width: 34px;
  height: 34px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: #344a70;
  color: #dce8ff;
  font-size: 11px;
  font-weight: 700;
}

.more {
  margin-left: auto;
  color: #91a0b7;
}

.main {
  min-width: 0;
  flex: 1;
}

.topbar {
  height: 88px;
  padding: 0 35px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #202b40;
  background: #10182a;
}

.breadcrumb {
  color: #75839b;
  font-size: 11px;
  margin-bottom: 6px;
}

.breadcrumb span {
  color: #c6d1e2;
}

.topbar h1 {
  font-size: 20px;
  margin: 0;
}

.top-actions {
  display: flex;
  align-items: center;
  gap: 19px;
}

.environment {
  color: #a7b4c9;
  font-size: 11px;
  display: flex;
  align-items: center;
  gap: 9px;
}

.notification {
  background: transparent;
  border: 0;
  color: #aab7cc;
  font-size: 22px;
  cursor: pointer;
}

@media (max-width: 700px) {
  .sidebar {
    width: 65px;
    padding: 20px 8px;
  }

  .brand {
    padding: 0 4px 35px;
  }

  .brand > div:last-child,
  .nav-label {
    display: none;
  }

  .nav-item {
    justify-content: center;
    padding: 13px 5px;
    font-size: 0;
  }

  .nav-icon {
    font-size: 17px;
  }

  .nav-count,
  .sidebar-bottom {
    display: none;
  }

  .topbar {
    padding: 0 15px;
  }

  .environment {
    display: none;
  }
}
</style>
