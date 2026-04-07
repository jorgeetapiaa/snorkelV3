/** HTTP helpers. Board symbols: . water, O miss, X hit — see ../constants.displaySymbolForShotResult. */

function joinBasePath(baseUrl: string, path: string): string {
  const base = baseUrl.replace(/\/$/, "");
  const p = path.startsWith("/") ? path : `/${path}`;
  return `${base}${p}`;
}

export async function fetchJson(
  baseUrl: string,
  path: string,
  init?: RequestInit
): Promise<{ ok: boolean; status: number; data: unknown }> {
  const url = joinBasePath(baseUrl, path);
  const headers: HeadersInit = {
    Accept: "application/json",
    ...init?.headers,
  };
  if (init?.body !== undefined) {
    (headers as Record<string, string>)["Content-Type"] = "application/json";
  }
  const res = await fetch(url, { ...init, headers });
  const text = await res.text();
  let data: unknown = {};
  if (text) {
    try {
      data = JSON.parse(text) as unknown;
    } catch {
      data = { raw: text };
    }
  }
  return { ok: res.ok, status: res.status, data };
}
