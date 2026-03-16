import { useMutation, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { onboardingApi } from "@/api/onboarding"

export function useHITL(runId: string, blockerId: string) {
  const queryClient = useQueryClient()

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["runs", runId] })
    void queryClient.invalidateQueries({ queryKey: ["runs", "list"] })
  }

  const proceedMutation = useMutation({
    mutationFn: () => onboardingApi.proceedHITL(runId, blockerId),
    onSuccess: () => {
      invalidate()
      toast.success("Agent resumed")
    },
    onError: (error: Error) => {
      toast.error("Could not resume agent", { description: error.message })
    },
  })

  const skipMutation = useMutation({
    mutationFn: () => onboardingApi.skipHITL(runId, blockerId),
    onSuccess: () => {
      invalidate()
      toast("Agent skipped")
    },
    onError: (error: Error) => {
      toast.error("Could not skip agent", { description: error.message })
    },
  })

  return {
    proceed: () => proceedMutation.mutate(),
    skip: () => skipMutation.mutate(),
    isProceedPending: proceedMutation.isPending,
    isSkipPending: skipMutation.isPending,
  }
}
