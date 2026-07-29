const configuredBaseUrl = (process.env.REACT_APP_API_BASE_URL || "").replace(
  /\/$/,
  ""
);

export async function apiRequest(path, options = {}) {
  const response = await fetch(`${configuredBaseUrl}/api${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail =
      typeof payload.detail === "string"
        ? payload.detail
        : `API 請求失敗 (${response.status})`;
    throw new Error(detail);
  }
  return payload;
}
