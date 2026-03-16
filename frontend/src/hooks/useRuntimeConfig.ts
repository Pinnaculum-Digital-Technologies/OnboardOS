import { queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { runtimeApi } from "@/api/runtime"
import type { RuntimeConfigUpdate } from "@/api/types"

export const runtimeConfigQueryOptions = queryOptions({
  queryKey: ["runtime", "config"],
  queryFn: runtimeApi.getConfig,
  staleTime: 1000 * 10,
  refetchInterval: 1000 * 15,
})

export function useRuntimeConfig() {
  return useQuery(runtimeConfigQueryOptions)
}

export function useUpdateRuntimeConfig() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: RuntimeConfigUpdate) => runtimeApi.updateConfig(payload),
    onSuccess: (config) => {
      queryClient.setQueryData(["runtime", "config"], config)
      void queryClient.invalidateQueries({ queryKey: ["runtime", "config"] })
    },
  })
}
