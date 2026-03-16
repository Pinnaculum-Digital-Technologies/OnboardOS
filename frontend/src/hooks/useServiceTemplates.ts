import { queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { templatesApi } from "@/api/templates"
import type { ServiceTemplateInput } from "@/api/types"

export const serviceTemplatesQueryOptions = queryOptions({
  queryKey: ["service-templates"],
  queryFn: templatesApi.listTemplates,
  staleTime: 1000 * 10,
})

export function useServiceTemplates() {
  return useQuery(serviceTemplatesQueryOptions)
}

export function useTemplateReadiness(templateIds: string[]) {
  const stableIds = [...templateIds].sort()

  return useQuery({
    queryKey: ["service-templates", "readiness", stableIds],
    queryFn: () => templatesApi.getReadiness(stableIds),
    enabled: stableIds.length > 0,
    staleTime: 1000 * 10,
  })
}

export function useCreateServiceTemplate() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: ServiceTemplateInput) => templatesApi.createTemplate(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["service-templates"] })
      toast.success("Service created")
    },
  })
}

export function useUpdateServiceTemplate() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ templateId, payload }: { templateId: string; payload: ServiceTemplateInput }) =>
      templatesApi.updateTemplate(templateId, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["service-templates"] })
      toast.success("Service updated")
    },
  })
}

export function useCloneServiceTemplate() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (templateId: string) => templatesApi.cloneTemplate(templateId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["service-templates"] })
      toast.success("Service duplicated")
    },
  })
}
