
<script setup lang="ts">
import { computed, ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import api from '../services/api'
import { useDevicesStore } from '../stores/devices'
import { useIncidentsStore } from '../stores/incidents'

interface DashboardSummary {
  total_devices: number
  online_devices: number
  offline_devices: number
  unknown_devices: number
  active_incidents: number
  average_latency: number
  availability: number
  total_checks: number
  period: string
}

interface MonitoringMetric {
  id: number
  device_id: number
  status: string
  latency: number | null
  packet_loss: number | null
  checked_at: string
}

const router = useRouter()
const devicesStore = useDevicesStore()
const incidentsStore = useIncidentsStore()



const summary = ref<DashboardSummary | null>(null)
const metrics = ref<MonitoringMetric[]>([])
const loading = ref(false)
const pageError = ref('')
const lastUpdated = ref('')

let refreshTimer: ReturnType<typeof setInterval> | undefined

const devices = computed(() => devicesStore.devices)

const onlineCount = computed(() =>
  summary.value?.online_devices ?? 0
)

const offlineCount = computed(() =>
  summary.value?.offline_devices ?? 0
)

const availability = computed(() =>
  (summary.value?.availability ?? 0).toFixed(1)
)

const recentDevices = computed(() =>
  devices.value.slice(0, 4)
)

const incidents = computed(() =>
  incidentsStore.incidents.slice(0, 2).map(incident => ({
    title: incident.title,
    device: incident.ip,
    severity: incident.severity,
    time: new Date(incident.startedAt).toLocaleTimeString(
      'en-GB',
      { hour: '2-digit', minute: '2-digit' }
    ),
  }))
)

const stats = computed(() => [
  {
    title: 'Total Devices',
    value: String(summary.value?.total_devices ?? 0),
    change: 'Registered devices',
    icon: '▣',
    color: 'blue',
  },
  {
    title: 'Online Devices',
    value: String(onlineCount.value),
    change: `${availability.value}% availability`,
    icon: '●',
    color: 'green',
  },
  {
    title: 'Offline Devices',
    value: String(offlineCount.value).padStart(2, '0'),
    change: 'Require attention',
    icon: '◉',
    color: 'red',
  },
  {
    title: 'Active Incidents',
    value: String(summary.value?.active_incidents ?? 0),
    change: 'Awaiting resolution',
    icon: '⚠',
    color: 'orange',
  },
])

const donutStyle = computed(() => ({
  background: `conic-gradient(#35c991 0 ${availability.value}%, #ed6671 ${availability.value}% 100%)`,
}))

const chartPoints = computed(() =>
  [...metrics.value]
    .filter(item => item.latency !== null)
    .reverse()
)

const chartPath = computed(() => {
  const points = chartPoints.value

  if (points.length < 2) return ''

  const maxLatency = Math.max(
    20,
    ...points.map(item => item.latency ?? 0)
  )

  const coordinates = points.map((item, index) => {
    const x = (index / (points.length - 1)) * 600
    const y = 190 - ((item.latency ?? 0) / maxLatency) * 170

    return { x, y }
  })

  const line = coordinates
    .map((point, index) =>
      `${index === 0 ? 'M' : 'L'}${point.x.toFixed(1)} ${point.y.toFixed(1)}`
    )
    .join(' ')

  return `${line} L600 190 L0 190 Z`
})

const latencyLine = computed(() => {
  const points = chartPoints.value

  if (points.length < 2) return ''

  const maxLatency = Math.max(
    20,
    ...points.map(item => item.latency ?? 0)
  )

  return points.map((item, index) => {
    const x = (index / (points.length - 1)) * 600
    const y = 190 - ((item.latency ?? 0) / maxLatency) * 170

    return `${index === 0 ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`
  }).join(' ')
})

async function fetchDashboardData() {
  loading.value = true
  pageError.value = ''

  try {
    const [response] = await Promise.all([
      api.get<DashboardSummary>('/dashboard/summary'),
      devicesStore.fetchDevices(),
      incidentsStore.fetchIncidents(),
    ])

    summary.value = response.data

    const firstDevice = devicesStore.devices[0]

    if (firstDevice) {
      const metricsResponse = await api.get<MonitoringMetric[]>(
        `/devices/${firstDevice.id}/metrics?limit=50`
      )

      metrics.value = metricsResponse.data
    } else {
      metrics.value = []
    }

    lastUpdated.value = new Date().toLocaleTimeString(
      'en-GB',
      { hour: '2-digit', minute: '2-digit', second: '2-digit' }
    )
  } catch (error) {
    if (axios.isAxiosError(error)) {
      const detail = error.response?.data?.detail

      pageError.value = typeof detail === 'string'
        ? detail
        : 'Cannot connect to NetPulse API.'
    } else {
      pageError.value = 'An unexpected error occurred.'
    }
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchDashboardData()
  refreshTimer = setInterval(fetchDashboardData, 30000)
})

onUnmounted(() => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
  }
})
</script>




<template>
  <div class="app">
    <main class="main">
      <div class="content">

        <!-- Welcome -->
        <section class="welcome">
          <div>
            <h2>Network Overview</h2>
            <p>Monitor your infrastructure and track network health.</p>
          </div>

          <button
            class="primary-button"
            @click="router.push('/devices')"
          >
            ＋ Add Device
          </button>
        </section>

        <!-- API Status -->
        <div class="demo-notice" :class="{ 'page-error': pageError }">
          <span>{{ pageError ? '⚠' : 'ⓘ' }}</span>
          {{ pageError || (loading
            ? 'Loading dashboard data...'
            : `Live monitoring is active. Last updated: ${lastUpdated}`) }}
        </div>

        <!-- Statistics -->
        <section class="stats-grid">
          <article
            v-for="stat in stats"
            :key="stat.title"
            class="stat-card"
          >
            <div class="stat-top">
              <span>{{ stat.title }}</span>
              <div :class="['stat-icon', stat.color]">
                {{ stat.icon }}
              </div>
            </div>

            <div class="stat-value">{{ stat.value }}</div>
            <div class="stat-change">{{ stat.change }}</div>
          </article>
        </section>

        <!-- Charts -->
        <section class="middle-grid">

          <!-- Network Performance -->
          <article class="panel performance">
            <div class="panel-heading">
              <div>
                <h3>Network Performance</h3>
                <p>Average network latency over time</p>
              </div>

              <select>
                <option>Last 24 hours</option>
                <option>Last 7 days</option>
              </select>
            </div>

            <div class="chart">
              <div class="chart-labels">
                <span>60 ms</span>
                <span>40 ms</span>
                <span>20 ms</span>
                <span>0 ms</span>
              </div>

              <div class="chart-area">
                <div class="grid-line line-1"></div>
                <div class="grid-line line-2"></div>
                <div class="grid-line line-3"></div>

                <svg
                  viewBox="0 0 600 190"
                  preserveAspectRatio="none"
                >
                  <defs>
                    <linearGradient
                      id="chartFill"
                      x1="0"
                      x2="0"
                      y1="0"
                      y2="1"
                    >
                      <stop
                        offset="0%"
                        stop-color="#5287f5"
                        stop-opacity=".3"
                      />
                      <stop
                        offset="100%"
                        stop-color="#5287f5"
                        stop-opacity="0"
                      />
                    </linearGradient>
                  </defs>

                  <path
                    v-if="chartPath"
                    :d="chartPath"
                    fill="url(#chartFill)"
                  />

                  <path
                    v-if="latencyLine"
                    :d="latencyLine"
                    fill="none"
                    stroke="#5287f5"
                    stroke-width="3"
                    vector-effect="non-scaling-stroke"
                  />
                </svg>

                <div
                  v-if="chartPoints.length < 2"
                  class="chart-empty"
                >
                  Not enough monitoring data to display the chart.
                </div>

                <div class="chart-times">
                  <span>12 AM</span>
                  <span>4 AM</span>
                  <span>8 AM</span>
                  <span>12 PM</span>
                  <span>4 PM</span>
                  <span>8 PM</span>
                </div>
              </div>
            </div>
          </article>

          <!-- Network Health -->
          <article class="panel health">
            <div class="panel-heading">
              <div>
                <h3>Network Health</h3>
                <p>Current device distribution</p>
              </div>
            </div>

            <div class="health-content">
              <div class="donut" :style="donutStyle">
                <div class="donut-inner">
                  <strong>{{ availability }}%</strong>
                  <span>Online</span>
                </div>
              </div>

              <div class="legend">
                <div>
                  <span class="dot green-bg"></span>
                  Online
                  <strong>{{ onlineCount }}</strong>
                </div>

                <div>
                  <span class="dot red-bg"></span>
                  Offline
                  <strong>{{ offlineCount }}</strong>
                </div>
              </div>
            </div>
          </article>

        </section>

        <!-- Bottom Section -->
        <section class="bottom-grid">

          <!-- Recent Devices -->
          <article class="panel devices-panel">
            <div class="panel-heading">
              <div>
                <h3>Recent Devices</h3>
                <p>Latest monitored network devices</p>
              </div>

              <RouterLink to="/devices" class="text-button">
                View all →
              </RouterLink>
            </div>

            <div class="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>DEVICE</th>
                    <th>IP ADDRESS</th>
                    <th>TYPE</th>
                    <th>STATUS</th>
                    <th>LATENCY</th>
                  </tr>
                </thead>

                <tbody>
                  <tr
                    v-for="device in recentDevices"
                    :key="device.id"
                  >
                    <td class="device-name">{{ device.name }}</td>
                    <td>{{ device.ip }}</td>
                    <td>{{ device.type }}</td>

                    <td>
                      <span
                        :class="[
                          'status',
                          device.status.toLowerCase()
                        ]"
                      >
                        {{ device.status }}
                      </span>
                    </td>

                    <td>{{ device.latency }}</td>
                  </tr>

                  <tr v-if="recentDevices.length === 0">
                    <td colspan="5" class="empty-incidents">
                      No devices registered yet.
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </article>

          <!-- Recent Incidents -->
          <article class="panel incidents-panel">
            <div class="panel-heading">
              <div>
                <h3>Recent Incidents</h3>
                <p>Issues requiring attention</p>
              </div>

              <RouterLink to="/incidents" class="text-button">
                View all →
              </RouterLink>
            </div>

            <div class="incident-list">
              <div
                v-if="incidents.length === 0"
                class="empty-incidents"
              >
                No incidents recorded yet.
              </div>

              <div
                v-for="incident in incidents"
                :key="incident.title + incident.time"
                class="incident"
              >
                <div class="incident-indicator"></div>

                <div class="incident-info">
                  <strong>{{ incident.title }}</strong>
                  <small>
                    {{ incident.device }} · {{ incident.time }}
                  </small>
                </div>

                <span
                  :class="[
                    'severity',
                    incident.severity.toLowerCase()
                  ]"
                >
                  {{ incident.severity }}
                </span>
              </div>
            </div>
          </article>

        </section>

        <!-- Footer -->
        <footer>
          NetPulse © 2026
          <span>Network Monitoring & Incident Management</span>
        </footer>

      </div>
    </main>
  </div>
</template>


<style>

@import url('https\://fonts.googleapis.com/css2?family=Inter:wght\@400;500;600;700;800&display=swap');

\* {

  box-sizing: border-box;

}

body {

  margin: 0;

  font-family: 'Inter', sans-serif;

  background: #0b1020;

  color: #e8edf8;

}

button, select {

  font: inherit;

}

button {

  cursor: pointer;

}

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

nav {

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

}

.nav-item:hover, .nav-item.active {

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

.connection strong, .profile strong {

  display: block;

  font-size: 11px;

}

.connection small, .profile small {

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

}

.content {

  max-width: 1600px;

  margin: auto;

  padding: 30px 35px;

}

.welcome {

  display: flex;

  align-items: center;

  justify-content: space-between;

  margin-bottom: 20px;

}

.welcome h2 {

  font-size: 19px;

  margin: 0 0 7px;

}

.welcome p, .panel-heading p {

  color: #8492a9;

  font-size: 11px;

  margin: 0;

}

.primary-button {

  background: #3975ed;

  color: white;

  border: 0;

  padding: 11px 16px;

  border-radius: 7px;

  font-size: 12px;

  font-weight: 600;

}

.primary-button:hover {

  background: #5287f5;

}

.demo-notice {

  padding: 12px 15px;

  border: 1px solid #35476a;

  background: #17243a;

  color: #b6c8e5;

  border-radius: 7px;

  font-size: 11px;

  margin-bottom: 20px;

}

.demo-notice span {

  color: #6da0ff;

  margin-right: 7px;

}

.stats-grid {

  display: grid;

  grid-template-columns: repeat(4, minmax(0, 1fr));

  gap: 16px;

  margin-bottom: 18px;

}

.stat-card, .panel {

  background: #121d30;

  border: 1px solid #26344b;

  border-radius: 10px;

}

.stat-card {

  padding: 19px;

}

.stat-top {

  display: flex;

  align-items: center;

  justify-content: space-between;

  color: #9aa9bf;

  font-size: 11px;

}

.stat-icon {

  width: 31px;

  height: 31px;

  display: grid;

  place-items: center;

  border-radius: 8px;

  background: #20334e;

}

.stat-icon.blue { color: #6fa2ff; }

.stat-icon.green { color: #3ed59b; }

.stat-icon.red { color: #ff727d; }

.stat-icon.orange { color: #ffb45e; }

.stat-value {

  font-size: 29px;

  font-weight: 700;

  margin: 16px 0 7px;

}

.stat-change {

  color: #7f8da5;

  font-size: 10px;

}

.middle-grid {

  display: grid;

  grid-template-columns: minmax(0, 1.8fr) minmax(260px, 1fr);

  gap: 17px;

  margin-bottom: 18px;

}

.panel {

  padding: 20px;

  min-width: 0;

}

.panel-heading {

  display: flex;

  align-items: flex-start;

  justify-content: space-between;

  gap: 10px;

}

.panel-heading h3 {

  margin: 0 0 7px;

  font-size: 13px;

}

.panel-heading select {

  background: #1a2940;

  border: 1px solid #35445c;

  color: #bdc9dc;

  border-radius: 6px;

  padding: 7px;

  font-size: 10px;

}

.chart {

  height: 195px;

  display: flex;

  margin-top: 22px;

}

.chart-labels {

  width: 42px;

  display: flex;

  flex-direction: column;

  justify-content: space-between;

  padding-bottom: 25px;

  color: #71819a;

  font-size: 9px;

}

.chart-area {

  flex: 1;

  position: relative;

  min-width: 0;

}

.chart-area svg {

  position: absolute;

  inset: 0 0 25px;

  width: 100%;

  height: calc(100% - 25px);

  overflow: visible;

}

.grid-line {

  position: absolute;

  left: 0;

  right: 0;

  border-top: 1px dashed #2a3850;

}

.line-1 { top: 0; }

.line-2 { top: 33%; }

.line-3 { top: 66%; }

.chart-times {

  position: absolute;

  bottom: 0;

  width: 100%;

  display: flex;

  justify-content: space-between;

  color: #71819a;

  font-size: 9px;

}

.health-content {

  display: flex;

  align-items: center;

  justify-content: space-around;

  gap: 15px;

  min-height: 180px;

}

.donut {

  width: 135px;

  height: 135px;

  border-radius: 50%;

  background: conic-gradient(#35c991 0 87.5%, #ed6671 87.5% 100%);

  display: grid;

  place-items: center;

  flex-shrink: 0;

}

.donut-inner {

  width: 103px;

  height: 103px;

  background: #121d30;

  border-radius: 50%;

  display: flex;

  flex-direction: column;

  align-items: center;

  justify-content: center;

}

.donut-inner strong {

  font-size: 20px;

}

.donut-inner span {

  color: #8492a9;

  font-size: 10px;

  margin-top: 4px;

}

.legend {

  display: grid;

  gap: 17px;

  font-size: 10px;

  color: #9caac0;

  min-width: 100px;

}

.legend div {

  display: flex;

  align-items: center;

  gap: 8px;

}

.legend strong {

  margin-left: auto;

  color: white;

}

.dot {

  width: 8px;

  height: 8px;

  border-radius: 50%;

}

.green-bg { background: #35c991; }

.red-bg { background: #ed6671; }

.bottom-grid {

  display: grid;

  grid-template-columns: minmax(0, 1.6fr) minmax(260px, 1fr);

  gap: 17px;

}

.text-button {

  border: 0;

  background: transparent;

  color: #6da0ff;

  font-size: 10px;
  text-decoration: none;
  cursor: pointer;

}

.table-wrapper {

  overflow-x: auto;

}

table {

  width: 100%;

  border-collapse: collapse;

  margin-top: 20px;

  white-space: nowrap;

}

th {

  text-align: left;

  color: #72829b;

  font-size: 9px;

  font-weight: 600;

  padding: 12px 9px;

  border-bottom: 1px solid #29374d;

}

td {

  padding: 14px 9px;

  border-bottom: 1px solid #202d42;

  color: #9aa9bf;

  font-size: 10px;

}

.device-name {

  color: #e1e9f6;

  font-weight: 600;

}

.status, .severity {

  display: inline-block;

  padding: 5px 8px;

  border-radius: 5px;

  font-size: 9px;

}

.status.online {

  color: #43d69e;

  background: #153b34;

}

.status.offline {

  color: #ff7d85;

  background: #42262f;

}

.incident-list {

  margin-top: 20px;

}

.incident {

  display: flex;

  align-items: center;

  gap: 10px;

  padding: 14px 0;

  border-bottom: 1px solid #26344a;

}

.incident-indicator {

  width: 3px;

  height: 34px;

  background: #ed6671;

  border-radius: 5px;

}

.incident-info {

  min-width: 0;

  flex: 1;

}

.incident-info strong {

  display: block;

  font-size: 10px;

  margin-bottom: 6px;

}

.incident-info small {

  color: #8492a9;

  font-size: 9px;

}

.severity.critical {

  color: #ff7c85;

  background: #42262f;

}

.severity.medium {

  color: #ffbc68;

  background: #403322;

}

footer {

  display: flex;

  justify-content: space-between;

  color: #71819a;

  font-size: 10px;

  padding: 25px 0 5px;

}

@media (max-width: 1100px) {

  .stats-grid { grid-template-columns: repeat(2, 1fr); }

  .middle-grid, .bottom-grid { grid-template-columns: 1fr; }

}

@media (max-width: 700px) {

  .sidebar { width: 65px; padding: 20px 8px; }

  .brand { padding: 0 4px 35px; }

  .brand > div:last-child, .nav-label, .nav-item:not(.active), .nav-item.active { font-size: 0; }

  .nav-item { justify-content: center; padding: 13px 5px; }

  .nav-icon { font-size: 17px; }

  .nav-count, .sidebar-bottom { display: none; }

  .topbar { padding: 0 15px; }

  .content { padding: 22px 15px; }

  .environment { display: none; }

  .stats-grid { gap: 10px; }

  .stat-card { padding: 13px; }

  .welcome { align-items: flex-start; gap: 10px; }

  .welcome h2 { font-size: 16px; }

  footer { gap: 10px; flex-wrap: wrap; }

  .page-error {
  border-color: #703542;
  background: #45242e;
  color: #ff818a;
}

.empty-incidents {
  padding: 25px 10px;
  color: #8492a9;
  font-size: 11px;
  text-align: center;
}

.chart-empty {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #8492a9;
  font-size: 12px;
}

}


</style>
