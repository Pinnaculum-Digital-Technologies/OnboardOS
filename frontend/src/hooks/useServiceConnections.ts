import { queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { serviceConnectionsApi } from "@/api/serviceConnections"
import type { CompleteConnectedServiceAuthInput, ConnectedServiceInput } from "@/api/types"

export const serviceConnectionsQueryOptions = queryOptions({
  queryKey: ["service-connections"],
  queryFn: serviceConnectionsApi.listConnections,
  staleTime: 1000 * 10,
})

export function useServiceConnections() {
  return useQuery(serviceConnectionsQueryOptions)
}

export function useCreateServiceConnection() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: ConnectedServiceInput) => serviceConnectionsApi.createConnection(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["service-connections"] })
      toast.success("Connected service created")
    },
  })
}

export function useStartServiceConnectionAuth() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (connectionId: string) => serviceConnectionsApi.startAuth(connectionId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["service-connections"] })
      toast.success("Authentication started")
    },
  })
}

export function useCompleteServiceConnectionAuth() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ connectionId, payload }: { connectionId: string; payload: CompleteConnectedServiceAuthInput }) =>
      serviceConnectionsApi.completeAuth(connectionId, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["service-connections"] })
      toast.success("Connected service marked ready")
    },
  })
}

export function useDeleteServiceConnection() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (connectionId: string) => serviceConnectionsApi.deleteConnection(connectionId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["service-connections"] })
      toast.success("Connected service removed")
    },
  })
}
