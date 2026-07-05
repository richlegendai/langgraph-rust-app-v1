import { describe, expect, it } from "vitest"
import { getQueryTimeoutMs, makeApi } from "./lib/api"
import { formatSidecarError, sidecarOfflineActionMessage } from "./lib/messages"

describe("makeApi", () => {
  it("builds a typed API facade when base URL is provided", () => {
    const api = makeApi("http://127.0.0.1:8765")

    expect(typeof api.health).toBe("function")
    expect(typeof api.indexDocuments).toBe("function")
    expect(typeof api.query).toBe("function")
  })
})

describe("query timeout", () => {
  it("keeps query client timeout longer than the configured Codex timeout", () => {
    expect(getQueryTimeoutMs(120)).toBe(130_000)
  })

  it("uses a bounded fallback for invalid timeout input", () => {
    expect(getQueryTimeoutMs(Number.NaN)).toBe(130_000)
  })
})

describe("sidecar messages", () => {
  it("adds a local action hint to network errors", () => {
    const message = formatSidecarError(
      "Request failed due to a network error: GET http://127.0.0.1:8765/health",
    )

    expect(message).toContain("bun run dev")
    expect(message).toContain("원본 오류")
  })

  it("keeps non-network errors unchanged", () => {
    expect(formatSidecarError("HTTP 500")).toBe("HTTP 500")
  })

  it("adds a settings hint to timeout errors", () => {
    const message = formatSidecarError("Request timed out: POST http://127.0.0.1:8765/query")

    expect(message).toContain("Timeout seconds")
    expect(message).toContain("원본 오류")
  })

  it("keeps the offline action message actionable", () => {
    expect(sidecarOfflineActionMessage).toContain("Sidecar URL")
  })
})
