import { request } from "../platform/api";

type FileDescription = {
  name: string;
  kind: "code" | "archive" | "image" | "other";
  byte_size: number;
  language: string | null;
  reviewable: boolean;
  reason: "unsupported_type" | "source_too_large" | "unsupported_encoding" | null;
};

export type AttachmentReport = FileDescription & { members: FileDescription[] };

export function inspectFile(file: File, signal: AbortSignal): Promise<AttachmentReport> {
  const body = new FormData();
  body.append("file", file);
  return request<AttachmentReport>("/submissions/inspect-files", { method: "POST", body, signal });
}
