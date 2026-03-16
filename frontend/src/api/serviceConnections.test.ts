import { beforeEach, describe, expect, it, vi } from "vitest"

const postMock = vi.fn()
const getMock = vi.fn()
const deleteMock = vi.fn()

vi.mock("@/api/client", () => ({
  apiClient: {
    get: getMock,
    post: postMock,
    delete: deleteMock,
  },
}))

describe("serviceConnectionsApi", () => {
  beforeEach(() => {
    postMock.mockReset()
    getMock.mockReset()
    deleteMock.mockReset()
  })

  it("uses an extended timeout when starting auth", async () => {
    postMock.mockResolvedValueOnce({ data: { ok: true } })
    const { serviceConnectionsApi } = await import("./serviceConnections")

    await serviceConnectionsApi.startAuth("service-1")

    expect(postMock).toHaveBeenCalledWith("/connected-services/service-1/start-auth", undefined, {
      timeout: 120000,
    })
  })

  it("uses an extended timeout when finishing auth", async () => {
    postMock.mockResolvedValueOnce({ data: { ok: true } })
    const { serviceConnectionsApi } = await import("./serviceConnections")

    await serviceConnectionsApi.completeAuth("service-1", { profile_path: null, remote_profile_id: null })

    expect(postMock).toHaveBeenCalledWith(
      "/connected-services/service-1/complete-auth",
      { profile_path: null, remote_profile_id: null },
      { timeout: 120000 },
    )
  })
})
