import { apiClient } from "@/api/client"
import type { ServiceTemplate, ServiceTemplateInput, TemplateReadinessResponse } from "@/api/types"

export const templatesApi = {
  async listTemplates(): Promise<ServiceTemplate[]> {
    const response = await apiClient.get<ServiceTemplate[]>("/services")
    return response.data
  },

  async createTemplate(payload: ServiceTemplateInput): Promise<ServiceTemplate> {
    const response = await apiClient.post<ServiceTemplate>("/services", payload)
    return response.data
  },

  async updateTemplate(templateId: string, payload: ServiceTemplateInput): Promise<ServiceTemplate> {
    const response = await apiClient.put<ServiceTemplate>(`/services/${templateId}`, payload)
    return response.data
  },

  async cloneTemplate(templateId: string): Promise<ServiceTemplate> {
    const response = await apiClient.post<ServiceTemplate>(`/services/${templateId}/clone`)
    return response.data
  },

  async getReadiness(templateIds: string[]): Promise<TemplateReadinessResponse> {
    const response = await apiClient.post<TemplateReadinessResponse>("/services/readiness", {
      template_ids: templateIds,
    })
    return response.data
  },
}
