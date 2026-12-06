
<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import axios from 'axios'
import api from '../services/api'
import { useDevicesStore } from '../stores/devices'
import { useIncidentsStore } from '../stores/incidents'

interface TrendPoint {
  time: string
  average_latency?: number
  average_packet_loss?: number
  total_checks?: number
}

interface DeviceAvailability {
  device_id: number
  name: string
  ip_address: string
  status: string
  total_checks: number
  online_checks: number
  offline_checks: number
  availability: number
}

interface DeviceAvailabilityResponse {
  period: string
  total_devices: number
  devices: DeviceAvailability[]
}

interface Performance {
  total_checks: number
  average_latency: number
  max_latency: number
  min_latency: number
  average_packet_loss: number
}

interface AnalyticsResponse {
  period: string
  latency_trend: TrendPoint[]
  packet_loss_trend: TrendPoint[]
  device_availability: DeviceAvailability[]
  performance: Performance
}

const devicesStore = useDevicesStore()
const incidentsStore = useIncidentsStore()


const analytics = ref<AnalyticsResponse | null>(null)
const availabilityData = ref<DeviceAvailabilityResponse | null>(null)
const selectedPeriod = ref<'24h' | '7d'>('24h')

const periodDescription = computed(() =>
  selectedPeriod.value === '7d' ? 'Last 7 days' : 'Last 24 hours'
)
const loading = ref(false)
const pageError = ref('')
const lastUpdated = ref('')
let refreshTimer: ReturnType<typeof setInterval> | undefined

const devices = computed(() => devicesStore.devices)
const incidents = computed(() => incidentsStore.incidents)

const totalDevices = computed(() => devices.value.length)
const onlineDevices = computed(() =>
  devices.value.filter(device => device.status === 'Online').length
)
const offlineDevices = computed(() =>
  devices.value.filter(device => device.status === 'Offline').length
)

const deviceAvailability = computed(() =>
  availabilityData.value?.devices ?? []
)

const totalChecks = computed(() =>
  analytics.value?.performance.total_checks ?? 0
)

const averageLatency = computed(() =>
  analytics.value?.performance.average_latency ?? 0
)

const maxLatency = computed(() =>
  analytics.value?.performance.max_latency ?? 0
)

const minLatency = computed(() =>
  analytics.value?.performance.min_latency ?? 0
)

const averagePacketLoss = computed(() =>
  analytics.value?.performance.average_packet_loss ?? 0
)

const availability = computed(() => {
  const total = deviceAvailability.value.reduce(
    (sum, device) => sum + device.total_checks, 0
  )
  const online = deviceAvailability.value.reduce(
    (sum, device) => sum + device.online_checks, 0
  )

  return total ? Number(((online / total) * 100).toFixed(2)) : 0
})

const currentAvailability = computed(() =>
  totalDevices.value
    ? Number(((onlineDevices.value / totalDevices.value) * 100).toFixed(2))
    : 0
)

const activeIncidents = computed(() =>
  incidents.value.filter(item => item.status !== 'Resolved').length
)

const resolvedIncidents = computed(() =>
  incidents.value.filter(item => item.status === 'Resolved').length
)

const totalIncidents = computed(() => incidents.value.length)

const severityStats = computed(() => [
  {
    name: 'Critical',
    count: incidents.value.filter(item => item.severity === 'Critical').length,
    color: '#ef5350',
  },
  {
    name: 'High',
    count: incidents.value.filter(item => item.severity === 'High').length,
    color: '#ff9800',
  },
  {
    name: 'Medium',
    count: incidents.value.filter(item => item.severity === 'Medium').length,
    color: '#f5c542',
  },
  {
    name: 'Low',
    count: incidents.value.filter(item => item.severity === 'Low').length,
    color: '#36b37e',
  },
])

const incidentStatusStats = computed(() => [
  {
    name: 'Open',
    count: incidents.value.filter(item => item.status === 'Open').length,
    color: '#ef5350',
  },
  {
    name: 'Acknowledged',
    count: incidents.value.filter(item => item.status === 'Acknowledged').length,
    color: '#f5a623',
  },
  {
    name: 'Resolved',
    count: resolvedIncidents.value,
    color: '#36b37e',
  },
])

const deviceTypeStats = computed(() => {
  const types = ['Router', 'Switch', 'Server', 'Computer', 'Access Point']

  return types.map(type => ({
    name: type,
    count: devices.value.filter(device => device.type === type).length,
  }))
})

const maxDeviceTypeCount = computed(() =>
  Math.max(1, ...deviceTypeStats.value.map(item => item.count))
)

const maxIncidentCount = computed(() =>
  Math.max(1, ...incidentStatusStats.value.map(item => item.count))
)

const donutStyle = computed(() => ({
  background: `conic-gradient(
    #36b37e 0% ${currentAvailability.value}%,
    #ef5350 ${currentAvailability.value}% 100%
  )`,
}))

const recentIncidents = computed(() => incidents.value.slice(0, 5))

const latencyTrend = computed(() => analytics.value?.latency_trend ?? [])
const packetLossTrend = computed(() => analytics.value?.packet_loss_trend ?? [])

function buildPolyline(values: number[], minimumRange = 1) {
  if (!values.length) return ''

  const maxValue = Math.max(minimumRange, ...values)
  const points = values.map((value, index) => {
    const x = values.length === 1
      ? 300
      : (index / (values.length - 1)) * 600
    const y = 180 - (value / maxValue) * 155

    return `${x.toFixed(1)},${y.toFixed(1)}`
  })

  return points.join(' ')
}

const latencyPolyline = computed(() =>
  buildPolyline(
    latencyTrend.value.map(item => item.average_latency ?? 0),
    1
  )
)

const packetLossPolyline = computed(() =>
  buildPolyline(
    packetLossTrend.value.map(item => item.average_packet_loss ?? 0),
    1
  )
)

function formatTrendTime(value: string) {
  if (!value) return '—'

  const date = new Date(value)

  if (selectedPeriod.value === '7d') {
    return date.toLocaleString('en-GB', {
      day: '2-digit',
      month: 'short',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  return date.toLocaleTimeString('en-GB', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

function formatDate(date: string) {
  return new Date(date).toLocaleString()
}


async function fetchAnalytics() {
  loading.value = true
  pageError.value = ''

  try {
    const [response, availabilityResponse] = await Promise.all([
      api.get<AnalyticsResponse>('/dashboard/analytics', {
        params: {
          period: selectedPeriod.value,
        },
      }),

      api.get<DeviceAvailabilityResponse>(
        '/dashboard/device-availability',
        {
          params: {
            period: selectedPeriod.value,
          },
        }
      ),

      devicesStore.fetchDevices(),
      incidentsStore.fetchIncidents(),
    ])

    analytics.value = response.data
    availabilityData.value = availabilityResponse.data

    lastUpdated.value = new Date().toLocaleTimeString('en-GB')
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

watch(selectedPeriod, () => {
  fetchAnalytics()
})

onMounted(() => {
  fetchAnalytics()
  refreshTimer = setInterval(fetchAnalytics, 30000)
})

onUnmounted(() => {
  if (refreshTimer) clearInterval(refreshTimer)
})
</script>

<template>
  <div class="analytics-page">

    <div class="page-heading">
      <div>
        <h2>Network Analytics</h2>
        <p>Monitor network performance and analyze your infrastructure.</p>
      </div>

      <div class="heading-actions">
        <select v-model="selectedPeriod" class="period-select">
          <option value="24h">Last 24 Hours</option>
          <option value="7d">Last 7 Days</option>
        </select>

        <div class="live-label">
          <span class="live-dot"></span>
          Current Snapshot
        </div>
      </div>
    </div>

    <!-- Key Metrics -->
    <div class="metrics-grid">
      <div class="metric-card">
        <div class="metric-icon blue">⌘</div>
        <div>
          <span>Total Devices</span>
          <h3>{{ totalDevices }}</h3>
          <small>Registered devices</small>
        </div>
      </div>

      <div class="metric-card">
        <div class="metric-icon green">↗</div>
        <div>
          <span>Average Latency</span>
          <h3>{{ averageLatency.toFixed(2) }} ms</h3>
          <small>Online monitoring checks</small>
        </div>
      </div>

      <div class="metric-card">
        <div class="metric-icon purple">✓</div>
        <div>
          <span>Availability</span>
          <h3>{{ availability.toFixed(2) }}%</h3>
          <small>{{ periodDescription }}</small>
        </div>
      </div>

      <div class="metric-card">
        <div class="metric-icon red">!</div>
        <div>
          <span>Packet Loss</span>
          <h3>{{ averagePacketLoss.toFixed(2) }}%</h3>
          <small>Average packet loss</small>
        </div>
      </div>
    </div>

    <div v-if="pageError" class="api-error">{{ pageError }}</div>

    <div class="analytics-meta">
      <span>{{ analytics?.period ?? 'Last 24 hours' }}</span>
      <span>{{ totalChecks }} successful checks</span>
      <span v-if="lastUpdated">Updated {{ lastUpdated }}</span>
      <span v-if="loading">Refreshing...</span>
    </div>

    <!-- Main Charts -->
    <div class="charts-grid">

      <!-- Availability Donut -->
      <section class="panel">
        <div class="panel-heading">
          <div>
            <h3>Device Availability</h3>
            <p>Online vs Offline devices</p>
          </div>
          <span class="panel-tag">Devices</span>
        </div>

        <div class="availability-content">
          <div class="donut-chart" :style="donutStyle">
            <div class="donut-center">
              <strong>{{ currentAvailability.toFixed(1) }}%</strong>
              <span>Online now</span>
            </div>
          </div>

          <div class="chart-legend">
            <div>
              <span class="legend-dot online"></span>
              <span>Online</span>
              <strong>{{ onlineDevices }}</strong>
            </div>

            <div>
              <span class="legend-dot offline"></span>
              <span>Offline</span>
              <strong>{{ offlineDevices }}</strong>
            </div>

            <div>
              <span class="legend-dot total"></span>
              <span>Total</span>
              <strong>{{ totalDevices }}</strong>
            </div>
          </div>
        </div>
      </section>

      <!-- Incident Status -->
      <section class="panel">
        <div class="panel-heading">
          <div>
            <h3>Incident Overview</h3>
            <p>Incidents by current status</p>
          </div>
          <span class="panel-tag">Incidents</span>
        </div>

        <div class="bar-list">
          <div
            v-for="item in incidentStatusStats"
            :key="item.name"
            class="bar-item"
          >
            <div class="bar-info">
              <span>{{ item.name }}</span>
              <strong>{{ item.count }}</strong>
            </div>

            <div class="bar-track">
              <div
                class="bar-fill"
                :style="{
                  width: `${(item.count / maxIncidentCount) * 100}%`,
                  background: item.color
                }"
              ></div>
            </div>
          </div>
        </div>

        <div class="incident-total">
          <span>Total Incidents</span>
          <strong>{{ totalIncidents }}</strong>
        </div>
      </section>

    </div>

    <!-- Monitoring Trends -->
    <div class="charts-grid trend-grid">
      <section class="panel">
        <div class="panel-heading">
          <div>
            <h3>Latency Trends</h3>
            <p>Average response time grouped by hour</p>
          </div>
          <span class="panel-tag">Milliseconds</span>
        </div>

        <div v-if="latencyTrend.length" class="trend-chart">
          <svg viewBox="0 0 600 200" preserveAspectRatio="none">
            <line v-for="line in [25, 75, 125, 180]" :key="line"
              x1="0" :y1="line" x2="600" :y2="line" class="chart-grid-line" />
            <polyline :points="latencyPolyline" class="latency-line" />
          </svg>
          <div class="trend-labels">
            <span>{{ formatTrendTime(latencyTrend[0]?.time ?? '') }}</span>
            <span>{{ formatTrendTime(latencyTrend[latencyTrend.length - 1]?.time ?? '') }}</span>
          </div>
        </div>
        <div v-else class="chart-empty">
          {{ loading ? 'Loading monitoring data...' : 'No latency history available yet.' }}
        </div>

        <div class="trend-summary">
          <span>Average <strong>{{ averageLatency.toFixed(2) }} ms</strong></span>
          <span>Peak <strong>{{ maxLatency.toFixed(2) }} ms</strong></span>
          <span>Minimum <strong>{{ minLatency.toFixed(2) }} ms</strong></span>
        </div>
      </section>

      <section class="panel">
        <div class="panel-heading">
          <div>
            <h3>Packet Loss Trends</h3>
            <p>Average packet loss grouped by hour</p>
          </div>
          <span class="panel-tag">Percentage</span>
        </div>

        <div v-if="packetLossTrend.length" class="trend-chart">
          <svg viewBox="0 0 600 200" preserveAspectRatio="none">
            <line v-for="line in [25, 75, 125, 180]" :key="line"
              x1="0" :y1="line" x2="600" :y2="line" class="chart-grid-line" />
            <polyline :points="packetLossPolyline" class="packet-loss-line" />
          </svg>
          <div class="trend-labels">
            <span>{{ formatTrendTime(packetLossTrend[0]?.time ?? '') }}</span>
            <span>{{ formatTrendTime(packetLossTrend[packetLossTrend.length - 1]?.time ?? '') }}</span>
          </div>
        </div>
        <div v-else class="chart-empty">
          {{ loading ? 'Loading monitoring data...' : 'No packet loss history available yet.' }}
        </div>

        <div class="trend-summary">
          <span>Average packet loss <strong>{{ averagePacketLoss.toFixed(2) }}%</strong></span>
          <span>Data points <strong>{{ packetLossTrend.length }}</strong></span>
        </div>
      </section>
    </div>

    <!-- Bottom Charts -->
    <div class="charts-grid bottom-grid">

      <!-- Device Types -->
      <section class="panel">
        <div class="panel-heading">
          <div>
            <h3>Device Distribution</h3>
            <p>Devices grouped by type</p>
          </div>
          <span class="panel-tag">Infrastructure</span>
        </div>

        <div class="bar-list">
          <div
            v-for="item in deviceTypeStats"
            :key="item.name"
            class="bar-item"
          >
            <div class="bar-info">
              <span>{{ item.name }}</span>
              <strong>{{ item.count }}</strong>
            </div>

            <div class="bar-track">
              <div
                class="bar-fill device-fill"
                :style="{
                  width: `${(item.count / maxDeviceTypeCount) * 100}%`
                }"
              ></div>
            </div>
          </div>
        </div>
      </section>

      <!-- Severity -->
      <section class="panel">
        <div class="panel-heading">
          <div>
            <h3>Incident Severity</h3>
            <p>Distribution by severity level</p>
          </div>
          <span class="panel-tag">Risk Analysis</span>
        </div>

        <div class="severity-list">
          <div
            v-for="item in severityStats"
            :key="item.name"
            class="severity-item"
          >
            <div class="severity-indicator" :style="{ background: item.color }"></div>
            <span>{{ item.name }}</span>
            <strong>{{ item.count }}</strong>
          </div>
        </div>
      </section>

    </div>

    <!-- Per-device Availability -->
    <section class="panel device-availability-panel">
      <div class="panel-heading">
        <div>
          <h3>Device Availability</h3>
          <small>{{ periodDescription }}</small>
        </div>
        <span class="panel-tag">Per Device</span>
      </div>

      <div v-if="deviceAvailability.length" class="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>Device</th>
              <th>IP Address</th>
              <th>Status</th>
              <th>Availability</th>
              <th>Online Checks</th>
              <th>Offline Checks</th>
              <th>Total Checks</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="device in deviceAvailability" :key="device.device_id">
              <td>{{ device.name }}</td>
              <td>{{ device.ip_address }}</td>
              <td>
                <span :class="['status-badge', device.status.toLowerCase()]">
                  {{ device.status }}
                </span>
              </td>
              <td>
                <div class="availability-cell">
                  <strong>{{ device.availability.toFixed(2) }}%</strong>
                  <div class="availability-track">
                    <div class="availability-fill"
                      :style="{ width: `${device.availability}%` }"></div>
                  </div>
                </div>
              </td>
              <td>{{ device.online_checks }}</td>
              <td>{{ device.offline_checks }}</td>
              <td>{{ device.total_checks }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else class="chart-empty">
        {{ loading ? 'Loading device availability...' : 'No device monitoring history available yet.' }}
      </div>
    </section>

    <!-- Recent Incidents -->
    <section class="panel recent-panel">
      <div class="panel-heading">
        <div>
          <h3>Recent Incidents</h3>
          <p>Latest network incidents</p>
        </div>

        <span class="panel-tag">{{ totalIncidents }} Total</span>
      </div>

      <div v-if="recentIncidents.length" class="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>Incident</th>
              <th>Device</th>
              <th>Severity</th>
              <th>Status</th>
              <th>Started At</th>
            </tr>
          </thead>

          <tbody>
            <tr v-for="incident in recentIncidents" :key="incident.id">
              <td>{{ incident.title }}</td>
              <td>
                <div class="device-cell">
                  <strong>{{ incident.deviceName }}</strong>
                  <small>{{ incident.ip }}</small>
                </div>
              </td>
              <td>
                <span :class="['status-badge', incident.severity.toLowerCase()]">
                  {{ incident.severity }}
                </span>
              </td>
              <td>
                <span :class="['status-badge', incident.status.toLowerCase()]">
                  {{ incident.status }}
                </span>
              </td>
              <td class="date-cell">{{ formatDate(incident.startedAt) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-else class="empty-state">
        <span>✓</span>
        <h4>No incidents recorded</h4>
        <p>Your network currently has no recorded incidents.</p>
      </div>
    </section>

    <div class="data-note">
      <span>ⓘ</span>
      Analytics are calculated from real monitoring results stored in the NetPulse database.
      Data covers {{ periodDescription.toLowerCase() }} and refreshes automatically every 30 seconds.
    </div>

  </div>
</template>

<style scoped>
.analytics-page {
  padding: 28px 32px 40px;
  color: #e8edf8;
}

.page-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 26px;
  gap: 16px;
}

.page-heading h2 {
  font-size: 23px;
  margin: 0 0 7px;
}

.page-heading p,
.panel-heading p {
  color: #8994aa;
  font-size: 12px;
  margin: 0;
}

.live-label {
  display: flex;
  align-items: center;
  gap: 8px;
  background: #172c2b;
  color: #53d6a0;
  border: 1px solid #285147;
  padding: 9px 13px;
  border-radius: 8px;
  font-size: 11px;
}

.live-dot {
  width: 7px;
  height: 7px;
  background: #36b37e;
  border-radius: 50%;
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.metric-card,
.panel {
  background: #121a2c;
  border: 1px solid #253047;
  border-radius: 12px;
}

.metric-card {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 20px;
}

.metric-icon {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  font-size: 20px;
  font-weight: 700;
}

.metric-icon.blue {
  background: #172d4b;
  color: #60a5fa;
}

.metric-icon.green {
  background: #15352e;
  color: #36b37e;
}

.metric-icon.red {
  background: #3c2029;
  color: #ef5350;
}

.metric-icon.purple {
  background: #2b2449;
  color: #a78bfa;
}

.metric-card span {
  display: block;
  color: #9ba7bb;
  font-size: 11px;
}

.metric-card h3 {
  font-size: 25px;
  margin: 5px 0;
}

.metric-card small {
  color: #66738b;
  font-size: 10px;
}

.charts-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
  margin-bottom: 18px;
}

.panel {
  padding: 22px;
  min-width: 0;
}

.panel-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 25px;
}

.panel-heading h3 {
  font-size: 15px;
  margin: 0 0 6px;
}

.panel-tag {
  background: #202b40;
  color: #9eabc0;
  padding: 6px 10px;
  border-radius: 6px;
  font-size: 10px;
  white-space: nowrap;
}

.availability-content {
  display: flex;
  align-items: center;
  justify-content: space-around;
  gap: 25px;
  min-height: 190px;
}

.donut-chart {
  width: 165px;
  height: 165px;
  flex-shrink: 0;
  border-radius: 50%;
  display: grid;
  place-items: center;
  position: relative;
}

.donut-chart::before {
  content: '';
  position: absolute;
  inset: 13px;
  border-radius: 50%;
  background: #121a2c;
}

.donut-center {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.donut-center strong {
  font-size: 27px;
}

.donut-center span {
  font-size: 10px;
  color: #8994aa;
}

.chart-legend {
  display: flex;
  flex-direction: column;
  gap: 18px;
  min-width: 130px;
}

.chart-legend div {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 11px;
  color: #aab4c7;
}

.chart-legend strong {
  margin-left: auto;
  color: #e8edf8;
}

.legend-dot {
  width: 9px;
  height: 9px;
  border-radius: 3px;
}

.legend-dot.online {
  background: #36b37e;
}

.legend-dot.offline {
  background: #ef5350;
}

.legend-dot.total {
  background: #64748b;
}

.bar-list {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.bar-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 9px;
  font-size: 11px;
}

.bar-info span {
  color: #aab4c7;
}

.bar-info strong {
  color: #e8edf8;
}

.bar-track {
  height: 8px;
  border-radius: 10px;
  background: #273248;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 10px;
  transition: width 0.3s ease;
}

.device-fill {
  background: linear-gradient(90deg, #4779db, #6ca9ff);
}

.incident-total {
  display: flex;
  justify-content: space-between;
  border-top: 1px solid #28334a;
  padding-top: 16px;
  margin-top: 25px;
  font-size: 12px;
  color: #8994aa;
}

.incident-total strong {
  color: #e8edf8;
}

.severity-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.severity-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #182237;
  border-radius: 8px;
  font-size: 12px;
  color: #b6c0d2;
}

.severity-indicator {
  width: 9px;
  height: 9px;
  border-radius: 3px;
}

.severity-item strong {
  margin-left: auto;
  color: #fff;
}

.recent-panel {
  margin-bottom: 18px;
}

.table-wrapper {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  min-width: 650px;
}

th {
  color: #7f8ba3;
  font-size: 10px;
  font-weight: 600;
  padding: 12px;
  border-bottom: 1px solid #28334a;
}

td {
  padding: 15px 12px;
  font-size: 11px;
  border-bottom: 1px solid #202b40;
  color: #c3ccda;
}

tbody tr:last-child td {
  border-bottom: none;
}

.device-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.device-cell strong {
  color: #e8edf8;
}

.device-cell small {
  color: #7f8ba3;
}

.status-badge {
  display: inline-block;
  padding: 5px 9px;
  border-radius: 5px;
  font-size: 10px;
  white-space: nowrap;
}

.critical {
  background: #45242b;
  color: #ff7777;
}

.high {
  background: #493321;
  color: #ffb46d;
}

.medium {
  background: #40391f;
  color: #f5d46b;
}

.low {
  background: #18392e;
  color: #61d6a2;
}

.open {
  background: #45242b;
  color: #ff7777;
}

.acknowledged {
  background: #493321;
  color: #ffb46d;
}

.resolved {
  background: #18392e;
  color: #61d6a2;
}

.date-cell {
  color: #8994aa;
  white-space: nowrap;
}

.empty-state {
  text-align: center;
  padding: 35px 15px;
}

.empty-state span {
  color: #36b37e;
  font-size: 25px;
}

.empty-state h4 {
  margin: 10px 0 5px;
}

.empty-state p {
  color: #8994aa;
  font-size: 11px;
}

.data-note {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  color: #8994aa;
  background: #172238;
  border: 1px solid #283650;
  padding: 13px 15px;
  border-radius: 8px;
  font-size: 11px;
  line-height: 1.6;
}

.data-note span {
  color: #6ca9ff;
}

@media (max-width: 1100px) {
  .metrics-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 750px) {
  .analytics-page {
    padding: 20px 15px;
  }

  .charts-grid {
    grid-template-columns: 1fr;
  }

  .page-heading {
    align-items: flex-start;
    flex-direction: column;
  }

  .availability-content {
    justify-content: space-evenly;
  }
}

@media (max-width: 450px) {
  .metrics-grid {
    grid-template-columns: 1fr;
  }

  .availability-content {
    flex-direction: column;
    padding: 10px 0;
  }
}

.api-error {
  margin-bottom: 16px;
  padding: 12px 15px;
  border: 1px solid #703542;
  border-radius: 8px;
  background: #45242e;
  color: #ff818a;
  font-size: 12px;
}

.analytics-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
  margin: -8px 0 20px;
  color: #8994aa;
  font-size: 11px;
}

.trend-grid {
  margin-top: 18px;
}

.trend-chart {
  height: 220px;
  width: 100%;
}

.trend-chart svg {
  width: 100%;
  height: 190px;
  overflow: visible;
}

.chart-grid-line {
  stroke: #28334a;
  stroke-width: 1;
  stroke-dasharray: 4 5;
}

.latency-line,
.packet-loss-line {
  fill: none;
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
  vector-effect: non-scaling-stroke;
}

.latency-line {
  stroke: #6ca9ff;
}

.packet-loss-line {
  stroke: #36b37e;
}

.trend-labels {
  display: flex;
  justify-content: space-between;
  color: #7f8ba3;
  font-size: 10px;
  padding-top: 4px;
}

.trend-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
  border-top: 1px solid #28334a;
  padding-top: 14px;
  margin-top: 8px;
  color: #8994aa;
  font-size: 11px;
}

.trend-summary strong {
  color: #e8edf8;
  margin-left: 4px;
}

.chart-empty {
  min-height: 180px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #8492a9;
  font-size: 12px;
  text-align: center;
}

.device-availability-panel {
  margin-bottom: 18px;
}

.availability-cell {
  min-width: 110px;
}

.availability-cell strong {
  display: block;
  margin-bottom: 6px;
  color: #e8edf8;
}

.availability-track {
  height: 6px;
  border-radius: 8px;
  background: #273248;
  overflow: hidden;
}

.availability-fill {
  height: 100%;
  border-radius: 8px;
  background: #36b37e;
}
.heading-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.period-select {
  background: #172238;
  color: #e8edf8;
  border: 1px solid #34425c;
  border-radius: 8px;
  padding: 9px 12px;
  font-size: 11px;
  outline: none;
  cursor: pointer;
}

.period-select:focus {
  border-color: #6ca9ff;
}

.period-select option {
  background: #121a2c;
  color: #e8edf8;
}

@media (max-width: 750px) {
  .heading-actions {
    flex-wrap: wrap;
  }
}

</style>
