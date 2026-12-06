
<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import axios from 'axios'
import { useIncidentsStore } from '../stores/incidents'
import { useDevicesStore } from '../stores/devices'

const incidentsStore = useIncidentsStore()
const devicesStore = useDevicesStore()

const incidents = computed(() => incidentsStore.incidents)

const searchQuery = ref('')
const statusFilter = ref('All')
const severityFilter = ref('All')
const pageError = ref('')

onMounted(async () => {
  try {
    pageError.value = ''

    if (devicesStore.devices.length === 0) {
      await devicesStore.fetchDevices()
    }

    await incidentsStore.fetchIncidents()
  } catch (error) {
    pageError.value = getErrorMessage(error)
  }
})

function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail

    return typeof detail === 'string'
      ? detail
      : 'Cannot connect to NetPulse API.'
  }

  return 'An unexpected error occurred.'
}

function isDeviceOnline(deviceId: number) {
  const device = devicesStore.devices.find(
    item => item.id === deviceId
  )

  return device?.status === 'Online'
}

const activeCount = computed(() =>
  incidents.value.filter(item => item.status !== 'Resolved').length
)

const resolvedCount = computed(() =>
  incidents.value.filter(item => item.status === 'Resolved').length
)

const criticalCount = computed(() =>
  incidents.value.filter(
    item => item.severity === 'Critical' && item.status !== 'Resolved'
  ).length
)

const filteredIncidents = computed(() => {
  const search = searchQuery.value.trim().toLowerCase()

  return incidents.value.filter(item => {
    const matchesSearch =
      item.deviceName.toLowerCase().includes(search) ||
      item.ip.toLowerCase().includes(search) ||
      item.title.toLowerCase().includes(search)

    const matchesStatus =
      statusFilter.value === 'All' ||
      item.status === statusFilter.value

    const matchesSeverity =
      severityFilter.value === 'All' ||
      item.severity === severityFilter.value

    return matchesSearch && matchesStatus && matchesSeverity
  })
})

async function acknowledgeIncident(id: number) {
  pageError.value = ''

  try {
    await incidentsStore.acknowledgeIncident(id)
  } catch (error) {
    pageError.value = getErrorMessage(error)
  }
}

async function resolveIncident(id: number) {
  pageError.value = ''

  try {
    await incidentsStore.updateIncidentStatus(id, 'Resolved')
  } catch (error) {
    pageError.value = getErrorMessage(error)
  }
}

function formatDate(date: string) {
  return new Date(date).toLocaleString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}
</script>




<template>
  <div class="incidents-page">

    <div v-if="pageError" class="form-error page-error">
      {{ pageError }}
    </div>

    <header class="page-header">
      <div>
        <h1>Incidents</h1>
        <p>Monitor, acknowledge and manage network incidents.</p>
      </div>

      <span class="live-indicator">
        <span class="live-dot"></span>
        Incident Monitoring
      </span>
    </header>

    <section class="stats-grid">

      <div class="stat-card">
        <div>
          <p>Total Incidents</p>
          <h2>{{ incidents.length }}</h2>
        </div>
        <div class="stat-icon blue">▤</div>
      </div>

      <div class="stat-card">
        <div>
          <p>Active Incidents</p>
          <h2>{{ activeCount }}</h2>
          <span class="stat-note">Requires attention</span>
        </div>
        <div class="stat-icon red">!</div>
      </div>

      <div class="stat-card">
        <div>
          <p>Critical Incidents</p>
          <h2>{{ criticalCount }}</h2>
          <span class="stat-note">Unresolved critical issues</span>
        </div>
        <div class="stat-icon orange">⚠</div>
      </div>

      <div class="stat-card">
        <div>
          <p>Resolved Incidents</p>
          <h2>{{ resolvedCount }}</h2>
          <span class="stat-note">Successfully resolved</span>
        </div>
        <div class="stat-icon green">✓</div>
      </div>

    </section>

    <section class="incidents-panel">

      <div class="panel-header">
        <div>
          <h2>Incident History</h2>
          <p>View and manage all detected incidents.</p>
        </div>

        <span class="incident-count">
          {{ filteredIncidents.length }} Incidents
        </span>
      </div>

      <div class="filters">

        <div class="search-box">
          <span>⌕</span>
          <input
            v-model="searchQuery"
            type="text"
            placeholder="Search by device, IP or incident..."
          />
        </div>

        <select v-model="statusFilter">
          <option value="All">All Status</option>
          <option value="Open">Open</option>
          <option value="Acknowledged">Acknowledged</option>
          <option value="Resolved">Resolved</option>
        </select>

        <select v-model="severityFilter">
          <option value="All">All Severity</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>

      </div>

      <div v-if="incidentsStore.loading" class="empty-state">
        <p>Loading incidents...</p>
      </div>

      <div
        v-else-if="filteredIncidents.length > 0"
        class="incident-list"
      >

        <article
          v-for="incident in filteredIncidents"
          :key="incident.id"
          class="incident-card"
        >

          <div class="incident-main">

            <div class="incident-icon">
              <span>!</span>
            </div>

            <div class="incident-info">

              <div class="incident-title-row">
                <h3>{{ incident.title }}</h3>

                <span
                  class="severity-badge"
                  :class="incident.severity.toLowerCase()"
                >
                  {{ incident.severity }}
                </span>
              </div>

              <p class="description">
                {{ incident.description }}
              </p>

              <div class="incident-meta">

                <span>
                  <strong>Device:</strong>
                  {{ incident.deviceName }}
                </span>

                <span>
                  <strong>IP:</strong>
                  {{ incident.ip }}
                </span>

                <span>
                  <strong>Started:</strong>
                  {{ formatDate(incident.startedAt) }}
                </span>

                <span v-if="incident.resolvedAt">
                  <strong>Resolved:</strong>
                  {{ formatDate(incident.resolvedAt) }}
                </span>

              </div>
            </div>

          </div>

          <div class="incident-footer">

            <span
              class="status-badge"
              :class="incident.status.toLowerCase()"
            >
              <span class="status-dot"></span>
              {{ incident.status }}
            </span>

            <div class="incident-actions">

              <button
                v-if="incident.status === 'Open'"
                class="acknowledge-button"
                @click="acknowledgeIncident(incident.id)"
              >
                Acknowledge
              </button>

              <button
                v-if="
                  incident.status !== 'Resolved' &&
                  isDeviceOnline(incident.deviceId)
                "
                class="resolve-button"
                @click="resolveIncident(incident.id)"
              >
                Resolve
              </button>

              <span
                v-else-if="incident.status !== 'Resolved'"
                class="waiting-label"
              >
                Waiting for device recovery
              </span>

            </div>

          </div>

        </article>

      </div>

      <div v-else class="empty-state">
        <div class="empty-icon">✓</div>

        <h3>
          {{
            incidents.length === 0
              ? 'No Incidents Yet'
              : 'No Matching Incidents'
          }}
        </h3>

        <p>
          {{
            incidents.length === 0
              ? 'When a device goes offline, its incident will appear here automatically.'
              : 'Try changing your search or filters.'
          }}
        </p>
      </div>

    </section>

    <div class="demo-notice">
      Incident records are stored in PostgreSQL.
      Live network monitoring is not enabled yet.
    </div>

  </div>
</template>


<style scoped>
.incidents-page {
  min-height: calc(100vh - 88px);
  padding: 36px;
  background: #0b1020;
  color: #e8edf8;
}

.page-header,
.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
}

.page-header {
  margin-bottom: 30px;
}

.page-header h1 {
  font-size: 27px;
  margin: 0 0 8px;
}

.page-header p,
.panel-header p {
  color: #8994aa;
  margin: 0;
  font-size: 13px;
}

.live-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #35d69a;
  background: #153c32;
  border: 1px solid #205744;
  border-radius: 20px;
  padding: 9px 13px;
  font-size: 11px;
}

.live-dot,
.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
  margin-bottom: 28px;
}

.stat-card {
  background: #141c30;
  border: 1px solid #263149;
  border-radius: 12px;
  padding: 21px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  min-width: 0;
}

.stat-card p {
  color: #8994aa;
  font-size: 13px;
  margin: 0 0 12px;
}

.stat-card h2 {
  font-size: 27px;
  margin: 0;
}

.stat-note {
  display: block;
  color: #75819a;
  font-size: 11px;
  margin-top: 8px;
}

.stat-icon {
  width: 43px;
  height: 43px;
  display: grid;
  place-items: center;
  border-radius: 11px;
  font-size: 20px;
  font-weight: bold;
}

.blue {
  color: #72a5ff;
  background: #1c3154;
}

.red {
  color: #ff727c;
  background: #46232e;
}

.orange {
  color: #ffb46d;
  background: #493321;
}

.green {
  color: #35d69a;
  background: #153c36;
}

.incidents-panel {
  background: #141c30;
  border: 1px solid #263149;
  border-radius: 12px;
  padding: 24px;
}

.panel-header {
  margin-bottom: 25px;
}

.panel-header h2 {
  font-size: 17px;
  margin: 0 0 7px;
}

.incident-count {
  background: #202c44;
  color: #a8b8d8;
  padding: 7px 12px;
  border-radius: 7px;
  font-size: 12px;
}

.filters {
  display: flex;
  gap: 12px;
  margin-bottom: 23px;
}

.search-box {
  flex: 1;
  min-width: 150px;
  display: flex;
  align-items: center;
  gap: 10px;
  background: #0e1628;
  border: 1px solid #2a3650;
  border-radius: 8px;
  padding: 0 13px;
}

.search-box span {
  color: #8290aa;
  font-size: 22px;
}

.search-box input {
  width: 100%;
  border: none;
  outline: none;
  background: transparent;
  color: #e8edf8;
  padding: 12px 0;
  font-size: 12px;
}

.filters select {
  min-width: 140px;
  background: #0e1628;
  color: #e8edf8;
  border: 1px solid #2a3650;
  border-radius: 8px;
  padding: 11px 13px;
  outline: none;
  font-size: 12px;
}

.incident-list {
  display: flex;
  flex-direction: column;
  gap: 13px;
}

.incident-card {
  background: #101a2d;
  border: 1px solid #293650;
  border-radius: 10px;
  padding: 20px;
  transition: border-color 0.2s;
}

.incident-card:hover {
  border-color: #435778;
}

.incident-main {
  display: flex;
  gap: 15px;
}

.incident-icon {
  width: 38px;
  height: 38px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  border-radius: 10px;
  background: #45242e;
  color: #ff818a;
  font-size: 20px;
  font-weight: bold;
}

.incident-info {
  flex: 1;
  min-width: 0;
}

.incident-title-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.incident-title-row h3 {
  margin: 0;
  color: #e8edf8;
  font-size: 14px;
}

.description {
  color: #8994aa;
  font-size: 12px;
  margin: 9px 0 15px;
}

.severity-badge {
  border-radius: 5px;
  padding: 5px 9px;
  font-size: 10px;
  font-weight: 600;
}

.severity-badge.critical {
  color: #ff818a;
  background: #45242e;
}

.severity-badge.high {
  color: #ffb46d;
  background: #493321;
}

.severity-badge.medium {
  color: #f3d16e;
  background: #423b22;
}

.severity-badge.low {
  color: #72b8ff;
  background: #203956;
}

.incident-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 20px;
}

.incident-meta span {
  color: #8290aa;
  font-size: 11px;
}

.incident-meta strong {
  color: #b9c5d9;
  font-weight: 600;
}

.incident-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
  border-top: 1px solid #253149;
  margin-top: 18px;
  padding-top: 15px;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  border-radius: 20px;
  padding: 6px 10px;
  font-size: 10px;
}

.status-badge.open {
  color: #ff818a;
  background: #45242e;
}

.status-badge.acknowledged {
  color: #ffb46d;
  background: #493321;
}

.status-badge.resolved {
  color: #35d69a;
  background: #153c32;
}

.incident-actions {
  display: flex;
  align-items: center;
  gap: 9px;
}

.incident-actions button {
  border: none;
  border-radius: 6px;
  padding: 8px 12px;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
  transition: filter 0.2s;
}

.incident-actions button:hover {
  filter: brightness(1.2);
}

.acknowledge-button {
  color: #ffb46d;
  background: #493321;
}

.resolve-button {
  color: #35d69a;
  background: #153c32;
}

.resolved-label {
  color: #35d69a;
  font-size: 11px;
  font-weight: 600;
}

.resolved-label span {
  margin-right: 5px;
}

.empty-state {
  text-align: center;
  padding: 65px 20px;
}

.empty-icon {
  width: 55px;
  height: 55px;
  display: grid;
  place-items: center;
  margin: 0 auto 17px;
  border-radius: 50%;
  background: #153c32;
  color: #35d69a;
  font-size: 25px;
}

.empty-state h3 {
  color: #e8edf8;
  font-size: 16px;
  margin: 0 0 9px;
}

.empty-state p {
  color: #8994aa;
  font-size: 12px;
  margin: 0;
}

.demo-notice {
  margin-top: 20px;
  color: #8290aa;
  font-size: 11px;
  text-align: center;
}

@media (max-width: 1000px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 650px) {
  .incidents-page {
    padding: 20px 14px;
  }

  .page-header {
    align-items: flex-start;
  }

  .live-indicator {
    display: none;
  }

  .filters {
    flex-direction: column;
  }

  .filters select {
    width: 100%;
  }

  .incidents-panel {
    padding: 15px;
  }

  .incident-footer {
    align-items: flex-start;
    flex-direction: column;
  }

  .incident-meta {
    flex-direction: column;
    gap: 8px;
  }
  .waiting-label {
  color: #ffb46d;
  background: #493321;
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 11px;
}
}
</style>
