const networkErrorHint =
  "sidecar에 연결할 수 없습니다. 개발 중이면 `bun run dev`를 실행하거나 설정의 Sidecar URL을 확인하세요."

const timeoutErrorHint =
  "질의응답이 제한 시간 안에 끝나지 않았습니다. Codex CLI 응답이 오래 걸리면 설정의 Timeout seconds를 늘린 뒤 다시 시도하세요."

export const sidecarOfflineActionMessage =
  "sidecar가 offline입니다. 먼저 `bun run dev`로 sidecar를 실행하거나 설정의 Sidecar URL을 확인하세요."

export const formatSidecarError = (message: string): string => {
  const normalizedMessage = message.toLowerCase()
  if (normalizedMessage.includes("timed out") || normalizedMessage.includes("timeout")) {
    return `${timeoutErrorHint} 원본 오류: ${message}`
  }

  if (!normalizedMessage.includes("network error")) {
    return message
  }

  return `${networkErrorHint} 원본 오류: ${message}`
}
