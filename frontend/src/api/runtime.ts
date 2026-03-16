import { apiClient } from "@/api/client"
import type { RuntimeConfig, RuntimeConfigUpdate } from "@/api/types"

export const runtimeApi = {
  async getConfig(): Promise<RuntimeConfig> {
    const response = await apiClient.get<RuntimeConfig>("/runtime/config")
    return response.data
  },

  async updateConfig(payload: RuntimeConfigUpdate): Promise<RuntimeConfig> {
    const response = await apiClient.patch<RuntimeConfig>("/runtime/config", payload)
    return response.data
  },
}
