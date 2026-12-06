

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import axios from 'axios'
import { useDevicesStore } from '../stores/devices'
import type { Device } from '../stores/devices'

const devicesStore = useDevicesStore()
const devices = computed(() => devicesStore.devices)

const searchQuery = ref('')
const statusFilter = ref('All')
const typeFilter = ref('All')

const showModal = ref(false)
const editingDeviceId = ref<number | null>(null)
const formError = ref('')
const pageError = ref('')
const saving = ref(false)

const form = ref<{
  name: string
  ip: string
  type: string
  location: string
  status: Device['status']
}>({
  name: '',
  ip: '',
  type: 'Router',
  location: '',
  status: 'Unknown',
})

onMounted(async () => {
  try {
    pageError.value = ''
    await devicesStore.fetchDevices()
  } catch (error) {
    pageError.value = getErrorMessage(error)
  }
})

function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    return error.response?.data?.detail || 'Cannot connect to NetPulse API.'
  }

  return 'An unexpected error occurred.'
}

const onlineCount = computed(() =>
  devices.value.filter(device => device.status === 'Online').length
)

const offlineCount = computed(() =>
  devices.value.filter(device => device.status === 'Offline').length
)

const knownDevicesCount = computed(() => onlineCount.value + offlineCount.value)

const availability = computed(() => {
  if (knownDevicesCount.value === 0) return '—'

  return ((onlineCount.value / knownDevicesCount.value) * 100).toFixed(1)
})

const filteredDevices = computed(() => {
  const search = searchQuery.value.trim().toLowerCase()

  return devices.value.filter(device => {
    const matchesSearch =
      device.name.toLowerCase().includes(search) ||
      device.ip.toLowerCase().includes(search) ||
      device.location.toLowerCase().includes(search)

    const matchesStatus =
      statusFilter.value === 'All' ||
      device.status === statusFilter.value

    const matchesType =
      typeFilter.value === 'All' ||
      device.type === typeFilter.value

    return matchesSearch && matchesStatus && matchesType
  })
})

function isValidIPv4(ip: string): boolean {
  const parts = ip.split('.')

  if (parts.length !== 4) return false

  return parts.every(part => {
    if (!/^\d+$/.test(part)) return false

    const number = Number(part)
    return number >= 0 && number <= 255
  })
}

function resetForm() {
  form.value = {
    name: '',
    ip: '',
    type: 'Router',
    location: '',
    status: 'Unknown',
  }

  formError.value = ''
}

function openAddModal() {
  editingDeviceId.value = null
  resetForm()
  showModal.value = true
}

function openEditModal(device: Device) {
  editingDeviceId.value = device.id

  form.value = {
    name: device.name,
    ip: device.ip,
    type: device.type,
    location: device.location,
    status: device.status,
  }

  formError.value = ''
  showModal.value = true
}

function closeModal() {
  showModal.value = false
  editingDeviceId.value = null
  resetForm()
}

async function saveDevice() {
  const name = form.value.name.trim()
  const ip = form.value.ip.trim()
  const location = form.value.location.trim()

  if (!name || !ip || !location) {
    formError.value = 'Please fill in all required fields.'
    return
  }

  if (!isValidIPv4(ip)) {
    formError.value = 'Please enter a valid IPv4 address.'
    return
  }

  const existingDevice = devices.value.find(
    device => device.ip === ip && device.id !== editingDeviceId.value
  )

  if (existingDevice) {
    formError.value = 'This IP address is already registered.'
    return
  }

  saving.value = true
  formError.value = ''

  try {
    if (editingDeviceId.value !== null) {
      await devicesStore.updateDevice(editingDeviceId.value, {
        name,
        ip,
        type: form.value.type,
        location,
        status: form.value.status,
        ...(form.value.status === 'Offline' ? { latency: '—' } : {}),
      })
    } else {
      await devicesStore.addDevice({
        name,
        ip,
        type: form.value.type,
        location,
        status: 'Unknown',
        latency: '—',
      })
    }

    closeModal()
  } catch (error) {
    formError.value = getErrorMessage(error)
  } finally {
    saving.value = false
  }
}

async function deleteDevice(id: number) {
  const confirmed = window.confirm(
    'Are you sure you want to delete this device?'
  )

  if (!confirmed) return

  pageError.value = ''

  try {
    await devicesStore.deleteDevice(id)
  } catch (error) {
    pageError.value = getErrorMessage(error)
  }
}
</script>


<template>
  <div class="devices-page">
    <div v-if="pageError" class="form-error page-error">
  {{ pageError }}
    </div>

    <header class="page-header">
      <div>
        <h1>Devices</h1>
        <p>Manage and monitor your network devices.</p>
      </div>

      <button class="add-button" @click="openAddModal">
        <span>+</span>
        Add Device
      </button>
    </header>

    <section class="stats-grid">

      <div class="stat-card">
        <div class="stat-info">
          <p>Total Devices</p>
          <h2>{{ devices.length }}</h2>
        </div>
        <div class="stat-icon blue">▣</div>
      </div>

      <div class="stat-card">
        <div class="stat-info">
          <p>Online Devices</p>
          <h2>{{ onlineCount }}</h2>
          <span class="stat-note">Currently reachable</span>
        </div>
        <div class="stat-icon green">✓</div>
      </div>

      <div class="stat-card">
        <div class="stat-info">
          <p>Offline Devices</p>
          <h2>{{ offlineCount }}</h2>
          <span class="stat-note">Not responding</span>
        </div>
        <div class="stat-icon red">!</div>
      </div>

      <div class="stat-card">
        <div class="stat-info">
          <p>Availability</p>
          <h2>{{ availability }}%</h2>
          <span class="stat-note">Based on demo data</span>
        </div>
        <div class="stat-icon purple">↗</div>
      </div>

    </section>

    <section class="devices-panel">

      <div class="panel-header">
        <div>
          <h2>All Devices</h2>
          <p>View and manage your registered devices</p>
        </div>

        <span class="device-count">
          {{ filteredDevices.length }} Devices
        </span>
      </div>

      <div class="filters">

        <div class="search-box">
          <span>⌕</span>
          <input
            v-model="searchQuery"
            type="text"
            placeholder="Search by name, IP or location..."
          />
        </div>

        <select v-model="statusFilter">
          <option value="All">All Status</option>
          <option value="Online">Online</option>
          <option value="Offline">Offline</option>
          <option value="Unknown">Unknown</option>
        </select>

        <select v-model="typeFilter">
          <option value="All">All Types</option>
          <option value="Router">Router</option>
          <option value="Switch">Switch</option>
          <option value="Server">Server</option>
          <option value="Computer">Computer</option>
          <option value="Access Point">Access Point</option>
        </select>

      </div>

      <div class="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>DEVICE NAME</th>
              <th>IP ADDRESS</th>
              <th>TYPE</th>
              <th>LOCATION</th>
              <th>STATUS</th>
              <th>LATENCY</th>
              <th>ACTIONS</th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="device in filteredDevices"
              :key="device.id"
            >
              <td>
                <div class="device-name">
                  <div class="device-avatar">
                    {{ device.name.charAt(0).toUpperCase() }}
                  </div>
                  <strong>{{ device.name }}</strong>
                </div>
              </td>

              <td class="ip-address">{{ device.ip }}</td>

              <td>
                <span class="type-badge">{{ device.type }}</span>
              </td>

              <td>{{ device.location }}</td>

              <td>
                <span
                  class="status-badge"
                  :class="device.status.toLowerCase()"
                >
                  <span class="status-dot"></span>
                  {{ device.status }}
                </span>
              </td>

              <td>
                <span v-if="device.latency && device.latency !== '—'">
                  {{ device.latency }}
                </span>
                <span v-else class="no-data">--</span>
              </td>

              <td>
                <div class="actions">
                  <button
                    class="action-button edit"
                    title="Edit device"
                    @click="openEditModal(device)"
                  >
                    Edit
                  </button>

                  <button
                    class="action-button delete"
                    title="Delete device"
                    @click="deleteDevice(device.id)"
                  >
                    Delete
                  </button>
                </div>
              </td>
            </tr>

            <tr v-if="devicesStore.loading">
              <td colspan="7" class="empty-state">Loading devices...</td>
            </tr>

            <tr v-else-if="filteredDevices.length === 0">
              <td colspan="7" class="empty-state">
                No devices found.
              </td>
            </tr>
          </tbody>
        </table>
      </div>

    </section>

    <div
      v-if="showModal"
      class="modal-overlay"
      @click.self="closeModal"
    >
      <div class="modal">

        <div class="modal-header">
          <div>
            <h2>
              {{ editingDeviceId !== null ? 'Edit Device' : 'Add New Device' }}
            </h2>
            <p>Enter the device information below.</p>
          </div>

          <button
            type="button"
            class="close-button"
            @click="closeModal"
          >
            ×
          </button>
        </div>

        <form @submit.prevent="saveDevice">

          <label>
            Device Name
            <input
              v-model="form.name"
              type="text"
              placeholder="e.g. Main Router"
              required
            />
          </label>

          <label>
            IP Address
            <input
              v-model="form.ip"
              type="text"
              placeholder="e.g. 192.168.1.1"
              required
            />
          </label>

          <label>
            Device Type
            <select v-model="form.type">
              <option>Router</option>
              <option>Switch</option>
              <option>Server</option>
              <option>Computer</option>
              <option>Access Point</option>
            </select>
          </label>

          <label>
            Location
            <input
              v-model="form.location"
              type="text"
              placeholder="e.g. Server Room"
              required
            />
          </label>

          <label v-if="editingDeviceId !== null">
            Device Status
            <select v-model="form.status">
              <option value="Unknown">Unknown</option>
              <option value="Online">Online</option>
              <option value="Offline">Offline</option>
            </select>
          </label>

          <p v-else class="stat-note">
            Status will be Unknown until monitoring starts.
          </p>

          <div class="modal-actions">
            <button
              type="button"
              class="cancel-button"
              @click="closeModal"
            >
              Cancel
            </button>

            <button type="submit" class="save-button" :disabled="saving">
              {{ editingDeviceId !== null ? 'Save Changes' : 'Add Device' }}
            </button>
          </div>

        </form>

      </div>
    </div>

    <div class="demo-notice">
      Demo Environment — Device information is currently stored locally and is not connected to real network monitoring.
    </div>

  </div>
</template>

<style scoped>
.devices-page {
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

.add-button,
.save-button {
  background: #5278f5;
  color: white;
  border: none;
  border-radius: 8px;
  padding: 12px 18px;
  cursor: pointer;
  font-weight: 600;
}

.add-button:hover,
.save-button:hover {
  background: #4265dc;
}

.add-button span {
  font-size: 19px;
  margin-right: 8px;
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

.stat-info p {
  color: #8994aa;
  font-size: 13px;
  margin: 0 0 12px;
}

.stat-info h2 {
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

.green {
  color: #35d69a;
  background: #153c36;
}

.red {
  color: #ff727c;
  background: #46232e;
}

.purple {
  color: #b29aff;
  background: #30264c;
}

.devices-panel {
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

.device-count {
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

.filters select,
.modal select,
.modal input {
  background: #0e1628;
  color: #e8edf8;
  border: 1px solid #2a3650;
  border-radius: 8px;
  padding: 11px 13px;
  outline: none;
  font-size: 12px;
}

.filters select {
  min-width: 130px;
}

.table-wrapper {
  width: 100%;
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  white-space: nowrap;
}

th {
  color: #7f8ba3;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.6px;
  padding: 15px 12px;
  border-bottom: 1px solid #29344a;
}

td {
  padding: 16px 12px;
  font-size: 12px;
  color: #b8c2d5;
  border-bottom: 1px solid #222d43;
}

tbody tr:hover {
  background: #19243a;
}

.device-name {
  display: flex;
  align-items: center;
  gap: 10px;
}

.device-name strong {
  color: #e8edf8;
  font-size: 12px;
}

.device-avatar {
  width: 30px;
  height: 30px;
  display: grid;
  place-items: center;
  border-radius: 8px;
  background: #253657;
  color: #8db3ff;
  font-weight: 700;
}

.ip-address {
  color: #91b4ff;
  font-family: monospace;
}

.type-badge {
  background: #202d45;
  color: #a8b9d7;
  padding: 5px 9px;
  border-radius: 5px;
  font-size: 10px;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  border-radius: 20px;
  padding: 6px 10px;
  font-size: 10px;
}

.status-badge.online {
  color: #38d69b;
  background: #153c32;
}

.status-badge.offline {
  color: #ff818a;
  background: #45242e;
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

.no-data {
  color: #68748b;
}

.actions {
  display: flex;
  gap: 7px;
}

.action-button {
  border: none;
  border-radius: 5px;
  padding: 6px 9px;
  cursor: pointer;
  font-size: 10px;
}

.edit {
  color: #8eb3ff;
  background: #203456;
}

.delete {
  color: #ff8991;
  background: #43252e;
}

.action-button:hover {
  filter: brightness(1.2);
}

.empty-state {
  text-align: center;
  padding: 35px;
  color: #8994aa;
}

.demo-notice {
  margin-top: 20px;
  color: #8290aa;
  font-size: 11px;
  text-align: center;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(3, 7, 18, 0.78);
  display: grid;
  place-items: center;
  padding: 20px;
  z-index: 1000;
}

.modal {
  width: 100%;
  max-width: 470px;
  background: #172137;
  border: 1px solid #303e58;
  border-radius: 14px;
  padding: 25px;
  box-shadow: 0 20px 60px #0008;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 25px;
}

.modal-header h2 {
  margin: 0 0 7px;
  font-size: 19px;
}

.modal-header p {
  margin: 0;
  color: #8994aa;
  font-size: 12px;
}

.close-button {
  background: transparent;
  border: none;
  color: #aab5c9;
  font-size: 25px;
  cursor: pointer;
  align-self: flex-start;
}

.modal form {
  display: flex;
  flex-direction: column;
  gap: 17px;
}

.modal label {
  display: flex;
  flex-direction: column;
  gap: 8px;
  color: #c6d0e1;
  font-size: 12px;
}

.modal input,
.modal select {
  width: 100%;
  padding: 12px;
}

.form-error {
  margin: 0;
  color: #ff818a;
  background: #45242e;
  border: 1px solid #713842;
  border-radius: 7px;
  padding: 10px 12px;
  font-size: 11px;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 10px;
}

.cancel-button {
  background: #27334b;
  color: #c6d0e1;
  border: none;
  border-radius: 8px;
  padding: 11px 16px;
  cursor: pointer;
}

@media (max-width: 1000px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 650px) {
  .devices-page {
    padding: 20px 14px;
  }

  .page-header {
    align-items: flex-start;
  }

  .stats-grid {
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }

  .stat-card {
    padding: 14px;
  }

  .filters {
    flex-direction: column;
  }

  .filters select {
    width: 100%;
  }

  .devices-panel {
    padding: 15px;
  }
  .status-badge.unknown {
  color: #a8b9d7;
  background: #202d45;
}

.page-error {
  margin-bottom: 20px;
}
}
</style>
