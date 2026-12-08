import { session, clearSession } from "./session.js";

export class ApiError extends Error {
  constructor(message, status, code) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

let onUnauthorized = () => {};
export const setUnauthorizedHandler = (handler) => { onUnauthorized = handler; };

export async function api(path, { method = "GET", body, blob = false } = {}) {
  const multipart = body instanceof FormData;
  let response;
  try {
    response = await fetch(path, {
      method,
      signal: AbortSignal.timeout(multipart ? 60000 : 15000),
      headers: {
        ...(!multipart && body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...(session.token ? { Authorization: `Bearer ${session.token}` } : {}),
      },
      body: body === undefined ? undefined : multipart ? body : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("网络连接失败，请刷新后核对操作结果", 0, "network_error");
  }
  if (response.status === 204) return null;
  if (response.ok) return blob ? response.blob() : response.json();
  const detail = (await response.json().catch(() => null))?.detail;
  if (response.status === 401 && session.token) {
    clearSession();
    onUnauthorized();
  }
  throw new ApiError(detail?.message || `请求失败（${response.status}）`, response.status, detail?.code);
}

export const ticketPath = (id) => `/api/v1/tickets/${encodeURIComponent(id)}`;

export async function uploadFiles(files) {
  if (!files.length || files.length > 5 || files.some((file) => !file.size || file.size > 10 * 1024 * 1024)) {
    throw new ApiError("请选择 1～5 个非空文件，单个文件不超过 10 MB", 422, "invalid_files");
  }
  const body = new FormData();
  for (const file of files) body.append("files", file);
  return (await api("/api/v1/attachments", { method: "POST", body })).items.map((file) => file.file_id);
}

export function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function downloadAttachment(file) {
  saveBlob(await api(`/api/v1/attachments/${encodeURIComponent(file.file_id)}`, { blob: true }), file.file_name);
}

export async function loadSession() {
  session.user = await api("/api/v1/me");
  session.systems = (await api("/api/v1/service-systems")).items;
}
