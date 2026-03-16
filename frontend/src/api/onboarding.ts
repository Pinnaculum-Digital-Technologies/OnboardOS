import { apiClient } from "@/api/client"
import type { EmployeeCreate, OnboardingRun } from "@/api/types"

export const onboardingApi = {
  async createRun(payload: EmployeeCreate): Promise<OnboardingRun> {
    const response = await apiClient.post<OnboardingRun>("/onboard", payload)
    return response.data
  },

  async listRuns(): Promise<OnboardingRun[]> {
    const response = await apiClient.get<OnboardingRun[]>("/runs")
    return response.data
  },

  async getRun(runId: string): Promise<OnboardingRun> {
    const response = await apiClient.get<OnboardingRun>(`/runs/${runId}`)
    return response.data
  },

  async archiveRun(runId: string): Promise<void> {
    await apiClient.post(`/runs/${runId}/archive`)
  },

  async restartRun(runId: string): Promise<OnboardingRun> {
    const response = await apiClient.post<OnboardingRun>(`/runs/${runId}/restart`)
    return response.data
  },

  async proceedHITL(runId: string, blockerId: string): Promise<void> {
    await apiClient.post(`/runs/${runId}/proceed`, { blocker_id: blockerId })
  },

  async skipHITL(runId: string, blockerId: string): Promise<void> {
    await apiClient.post(`/runs/${runId}/skip`, { blocker_id: blockerId })
  },
}
