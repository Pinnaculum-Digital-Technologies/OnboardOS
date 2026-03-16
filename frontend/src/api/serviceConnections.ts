import { apiClient } from "@/api/client"
import type {
  CompleteConnectedServiceAuthInput,
  CompleteConnectedServiceAuthResponse,
  ConnectedService,
  ConnectedServiceAuthResponse,
  ConnectedServiceInput,
} from "@/api/types"

export const serviceConnectionsApi = {
  async listConnections(): Promise<ConnectedService[]> {
    const response = await apiClient.get<ConnectedService[]>("/connected-services")
    return response.data
  },

  async createConnection(payload: ConnectedServiceInput): Promise<ConnectedService> {
    const response = await apiClient.post<ConnectedService>("/connected-services", payload)
    return response.data
  },

  async startAuth(connectionId: string): Promise<ConnectedServiceAuthResponse> {
    const response = await apiClient.post<ConnectedServiceAuthResponse>(
      `/connected-services/${connectionId}/start-auth`,
      undefined,
      { timeout: 120000 },
    )
    return response.data
  },

  async completeAuth(connectionId: string, payload: CompleteConnectedServiceAuthInput): Promise<CompleteConnectedServiceAuthResponse> {
    const response = await apiClient.post<CompleteConnectedServiceAuthResponse>(
      `/connected-services/${connectionId}/complete-auth`,
      payload,
      { timeout: 120000 },
    )
    return response.data
  },

  async deleteConnection(connectionId: string): Promise<void> {
    await apiClient.delete(`/connected-services/${connectionId}`)
  },
}
