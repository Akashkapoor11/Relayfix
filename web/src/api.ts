import { z } from "zod";
import { workspace, revision, measurements } from "./contracts";

async function request<T>(
  path: string,
  schema: z.ZodType<T>,
  secret?: string,
): Promise<T> {
  const headers: Record<string, string> = {};
  if (new URLSearchParams(window.location.search).get("demo") === "1")
    headers["X-Relay-Mode"] = "sandbox";
  const write = secret !== undefined;
  if (write) {
    headers["X-Relay"] = "1";
    headers["X-Review-Key"] = secret;
  }
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 100000);
  try {
    const response = await fetch("/api/" + path, {
      headers,
      method: write ? "POST" : "GET",
      cache: "no-store",
      signal: controller.signal,
    });
    const id = response.headers.get("X-Request-ID")?.slice(0, 10);
    const ref = id ? " (Request " + id + ")" : "";
    const data: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      const error = z.object({ detail: z.string() }).safeParse(data);
      throw new Error(
        (error.success
          ? error.data.detail
          : "Service unavailable. Please refresh.") + ref,
      );
    }
    const parsed = schema.safeParse(data);
    if (!parsed.success)
      throw new Error("Unexpected server response. Refresh the page." + ref);
    return parsed.data;
  } catch (e) {
    if (controller.signal.aborted)
      throw new Error(
        "Request timed out. Refresh to check its status before trying again.",
      );
    throw e;
  } finally {
    clearTimeout(timeout);
  }
}
export const api = {
  state: () => request("state", workspace),
  benchmark: () => request("benchmark", measurements),
  update: (action: string, id: number, rev: number, key: string) =>
    request(action + "/" + id + "?rev=" + rev, revision, key),
};
