
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '../services/api'

export interface Incident {
  id: number
  deviceId: number
  deviceName: string
  ip: string
  severity: 'Critical' | 'High' | 'Medium' | 'Low'
  status: 'Open' | 'Acknowledged' | 'Resolved'
  title: string
  description: string
  startedAt: string
  resolvedAt: string | null
}

interface ApiIncident {
  id: number
  device_id: number
  severity: string
  status: string
  started_at: string
  resolved_at: string | null
}

interface ApiDevice {
  id: number
  name: string
  ip_address: string
  status: string
}


export const useIncidentsStore = defineStore('incidents', () => {
  const incidents = ref<Incident[]>([])
  const loading = ref(false)

  const activeIncidents = computed(() =>
    incidents.value.filter(item => item.status !== 'Resolved')
  )

  const resolvedIncidents = computed(() =>
    incidents.value.filter(item => item.status === 'Resolved')
  )

  function mapIncident(
    incident: ApiIncident,
    device?: ApiDevice
  ): Incident {
    const deviceName = device?.name ?? `Device #${incident.device_id}`
    const ip = device?.ip_address ?? 'Unknown'

    return {
      id: incident.id,
      deviceId: incident.device_id,
      deviceName,
      ip,
      severity: incident.severity as Incident['severity'],
      status: incident.status as Incident['status'],
      title: `${deviceName} is Offline`,
      description: `Device ${deviceName} (${ip}) is unreachable.`,
      startedAt: incident.started_at,
      resolvedAt: incident.resolved_at,
    }
  }

  async function fetchIncidents() {
    loading.value = true

    try {
      const [incidentResponse, deviceResponse] = await Promise.all([
        api.get<ApiIncident[]>('/incidents/'),
        api.get<ApiDevice[]>('/devices/'),
      ])

      const devices = deviceResponse.data

      incidents.value = incidentResponse.data.map(incident => {
        const device = devices.find(
          item => item.id === incident.device_id
        )

        return mapIncident(incident, device)
      })
    } finally {
      loading.value = false
    }
  }

  async function createIncident(device: {
    id: number
    name: string
    ip: string
  }) {
    const existingIncident = incidents.value.find(
      item =>
        item.deviceId === device.id &&
        item.status !== 'Resolved'
    )

    if (existingIncident) return

    const response = await api.post<ApiIncident>('/incidents/', {
      device_id: device.id,
      severity: 'Critical',
      status: 'Open',
    })

    incidents.value.unshift(
      mapIncident(response.data, {
        id: device.id,
        name: device.name,
        ip_address: device.ip,
        status: 'Offline',
      })
    )
  }

  async function resolveIncident(deviceId: number) {
    const incident = incidents.value.find(
      item => item.deviceId === deviceId && item.status !== 'Resolved'
    )

    if (!incident) return

    await updateIncidentStatus(incident.id, 'Resolved')
  }

  async function acknowledgeIncident(id: number) {
    const incident = incidents.value.find(item => item.id === id)

    if (!incident || incident.status !== 'Open') return

    await updateIncidentStatus(id, 'Acknowledged')
  }

  async function updateIncidentStatus(
    id: number,
    status: Incident['status']
  ) {
    const response = await api.patch<ApiIncident>(
      `/incidents/${id}`,
      { status }
    )

    const index = incidents.value.findIndex(item => item.id === id)

    if (index !== -1) {
      const existing = incidents.value[index]

      if (existing) {
        incidents.value[index] = {
          ...existing,
          status: response.data.status as Incident['status'],
          resolvedAt: response.data.resolved_at,
        }
      }
    }
  }

  return {
    incidents,
    loading,
    activeIncidents,
    resolvedIncidents,
    fetchIncidents,
    createIncident,
    resolveIncident,
    acknowledgeIncident,
    updateIncidentStatus,
  }
})
