// 비드메이트 API 클라이언트 — FastAPI 백엔드 호출. 목업 교체 seam의 실제 구현.
import type { Draft } from "@/data/mockDraft";

const BASE = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

export type UploadAsset = { uri: string; name: string; mimeType?: string; file?: File };
export type UploadFiles = { notice: UploadAsset; rfp: UploadAsset; db: UploadAsset; forms?: UploadAsset };

async function errText(r: Response): Promise<string> {
  try {
    const j = await r.json();
    return j.detail ?? j.error ?? `HTTP ${r.status}`;
  } catch {
    return `HTTP ${r.status}`;
  }
}

function appendFile(fd: FormData, key: string, a: UploadAsset) {
  if (a.file) {
    fd.append(key, a.file, a.name);
  } else {
    // 네이티브: RN FormData의 파일 디스크립터
    fd.append(key, { uri: a.uri, name: a.name, type: a.mimeType ?? "application/octet-stream" } as unknown as Blob);
  }
}

export async function health(): Promise<{ status: string; llm: string }> {
  const r = await fetch(`${BASE}/api/health`);
  if (!r.ok) throw new Error(await errText(r));
  return r.json();
}

export async function analyzeSample(): Promise<Draft> {
  const r = await fetch(`${BASE}/api/analyze-sample`, { method: "POST" });
  if (!r.ok) throw new Error(await errText(r));
  return r.json();
}

export async function analyze(files: UploadFiles): Promise<Draft> {
  const fd = new FormData();
  appendFile(fd, "notice", files.notice);
  appendFile(fd, "rfp", files.rfp);
  appendFile(fd, "db", files.db);
  if (files.forms) appendFile(fd, "forms", files.forms);
  const r = await fetch(`${BASE}/api/analyze`, { method: "POST", body: fd });
  if (!r.ok) throw new Error(await errText(r));
  return r.json();
}

export async function exportHwpx(sessionId: string): Promise<void> {
  const r = await fetch(`${BASE}/api/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId }),
  });
  if (!r.ok) throw new Error(await errText(r));
  const blob = await r.blob();
  if (typeof document !== "undefined") {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "완성본_초안.hwpx";
    a.click();
    URL.revokeObjectURL(url);
  }
}
