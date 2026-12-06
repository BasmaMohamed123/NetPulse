
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '../services/api'
import { useIncidentsStore } from './incidents'

export interface Device {
  id: number
  name: string
  ip: string
  type: string
  location: string
  status: 'Online' | 'Offline' | 'Unknown'
  latency: string
}

interface ApiDevice {
  id: number
  name: string
  ip_address: string
  device_type: string
  location: string
  status: 'Online' | 'Offline' | 'Unknown'
}



export const useDevicesStore = defineStore('devices', () => {
  const incidentsStore = useIncidentsStore()

  const devices = ref<Device[]>([])
  const loading = ref(false)

  const onlineCount = computed(() =>
    devices.value.filter(device => device.status === 'Online').length
  )

  const offlineCount = computed(() =>
    devices.value.filter(device => device.status === 'Offline').length
  )

  function mapDevice(device: ApiDevice): Device {
    return {
      id: device.id,
      name: device.name,
      ip: device.ip_address,
      type: device.device_type,
      location: device.location,
      status: device.status,
      latency: '—',
    }
  }

  async function fetchDevices() {
    loading.value = true

    try {
      const response = await api.get<ApiDevice[]>('/devices/')
      devices.value = response.data.map(mapDevice)
    } finally {
      loading.value = false
    }
  }

  async function addDevice(device: Omit<Device, 'id'>) {
    const response = await api.post<ApiDevice>('/devices/', {
      name: device.name,
      ip_address: device.ip,
      device_type: device.type,
      location: device.location,
      status: 'Unknown',
    })

    const newDevice = mapDevice(response.data)
    devices.value.push(newDevice)

    return newDevice
  }

  async function updateDevice(id: number, updatedData: Partial<Device>) {
    const existingDevice = devices.value.find(device => device.id === id)

    if (!existingDevice) return

    const apiData: Record<string, string> = {}

    if (updatedData.name !== undefined) {
      apiData.name = updatedData.name
    }

    if (updatedData.ip !== undefined) {
      apiData.ip_address = updatedData.ip
    }

    if (updatedData.type !== undefined) {
      apiData.device_type = updatedData.type
    }

    if (updatedData.location !== undefined) {
      apiData.location = updatedData.location
    }

    if (updatedData.status !== undefined) {
      apiData.status = updatedData.status
    }

    const response = await api.put<ApiDevice>(
      `/devices/${id}`,
      apiData
    )

    const updatedDevice = mapDevice(response.data)

    const oldStatus = existingDevice.status

    const index = devices.value.findIndex(device => device.id === id)

    if (index !== -1) {
      devices.value[index] = updatedDevice
    }

    if (
      oldStatus !== 'Offline' &&
      updatedDevice.status === 'Offline'
    ) {
      incidentsStore.createIncident(updatedDevice)
    }

    if (
      oldStatus === 'Offline' &&
      updatedDevice.status === 'Online'
    ) {
      incidentsStore.resolveIncident(id)
    }

    return updatedDevice
  }

  async function deleteDevice(id: number) {
    await api.delete(`/devices/${id}`)

    devices.value = devices.value.filter(device => device.id !== id)
  }

  return {
    devices,
    loading,
    onlineCount,
    offlineCount,
    fetchDevices,
    addDevice,
    updateDevice,
    deleteDevice,
  }
})
