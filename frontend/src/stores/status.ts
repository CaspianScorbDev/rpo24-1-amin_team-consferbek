import { reactive } from 'vue'

import { api, errorMessage } from '@/api/client'
import type { ServiceStatus } from '@/types'

export const serviceStatus = reactive({
  loading: false,
  loaded: false,
  data: null as ServiceStatus | null,
  error: '',
})

let inflight: Promise<void> | null = null

export async function loadStatus(force = false): Promise<void> {
  if (inflight) return inflight
  if (serviceStatus.loaded && !force) return

  serviceStatus.loading = true
  inflight = (async () => {
    try {
      serviceStatus.data = await api.status()
      serviceStatus.error = ''
    } catch (error) {
      serviceStatus.error = errorMessage(error)
    } finally {
      serviceStatus.loading = false
      serviceStatus.loaded = true
      inflight = null
    }
  })()

  return inflight
}
