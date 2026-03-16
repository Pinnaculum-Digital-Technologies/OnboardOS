import { queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { onboardingApi } from "@/api/onboarding"
import type { EmployeeCreate } from "@/api/types"

const ACTIVE_STATUSES = new Set(["pending", "running", "blocked"])

export const runsListQueryOptions = queryOptions({
  queryKey: ["runs", "list"],
  queryFn: onboardingApi.listRuns,
  staleTime: 1000 * 30,
  refetchInterval: 5000,
})

export const runQueryOptions = (runId: string) =>
  queryOptions({
    queryKey: ["runs", runId],
    queryFn: () => onboardingApi.getRun(runId),
    refetchInterval: (query) => (ACTIVE_STATUSES.has(query.state.data?.status ?? "") ? 2000 : false),
  })

export function useRuns() {
  return useQuery(runsListQueryOptions)
}

export function useRun(runId: string) {
  return useQuery(runQueryOptions(runId))
}

export function useOnboardingRun(runId: string) {
  return useRun(runId)
}

export function useCreateRun() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: EmployeeCreate) => onboardingApi.createRun(payload),
    onSuccess: (run) => {
      queryClient.setQueryData(["runs", run.id], run)
      void queryClient.invalidateQueries({ queryKey: ["runs", "list"] })
    },
  })
}

export function useArchiveRun() {
  const queryClient = useQueryClient()

  const mutation = useMutation({
    mutationFn: (runId: string) => onboardingApi.archiveRun(runId),
    onSuccess: async (_, runId) => {
      queryClient.removeQueries({ queryKey: ["runs", runId], exact: true })
      await queryClient.invalidateQueries({ queryKey: ["runs", "list"] })
      toast.success("Run archived")
    },
    onError: (error: Error) => {
      toast.error("Could not archive run", { description: error.message })
    },
  })

  return {
    archiveRun: mutation.mutateAsync,
    isPending: mutation.isPending,
  }
}

export function useRestartRun() {
  const queryClient = useQueryClient()

  const mutation = useMutation({
    mutationFn: (runId: string) => onboardingApi.restartRun(runId),
    onSuccess: async (run, sourceRunId) => {
      queryClient.setQueryData(["runs", run.id], run)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["runs", "list"] }),
        queryClient.invalidateQueries({ queryKey: ["runs", sourceRunId] }),
      ])
      toast.success("New run started")
    },
    onError: (error: Error) => {
      toast.error("Could not restart run", { description: error.message })
    },
  })

  return {
    restartRun: mutation.mutateAsync,
    isPending: mutation.isPending,
  }
}
