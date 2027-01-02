export interface Status {
  ready: boolean;
  error: string | null;
  unreachable?: boolean;
}

export interface LibraryDocument {
  path: string;
  name: string;
  source: string;
  size: number;
}

export type ChatEvent =
  | { type: "tool_call"; id: string; name: string; args: Record<string, unknown> }
  | { type: "progress"; text: string }
  | { type: "tool_result"; id: string; output: string; failed: boolean }
  | { type: "answer"; text: string }
  | { type: "error"; message: string };

export class UnreachableError extends Error {}

const UNREACHABLE = "Can't reach the API server. Check that it is running on port 8000.";

async function request(path: string, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch (error) {
    if (init?.signal?.aborted) throw error;
    throw new UnreachableError(UNREACHABLE);
  }
  if (response.ok) return response;

  const body: unknown = await response.json().catch(() => null);
  if (body && typeof body === "object" && "detail" in body) {
    throw new Error(
      typeof body.detail === "string" ? body.detail : "The server rejected this request.",
    );
  }
  // The dev proxy answers with an empty error when the API is down
  throw new UnreachableError(UNREACHABLE);
}

export async function getStatus(): Promise<Status> {
  return (await request("/api/status")).json();
}

export async function getDocuments(): Promise<LibraryDocument[]> {
  return (await request("/api/documents")).json();
}

export async function uploadDocument(file: File): Promise<void> {
  const body = new FormData();
  body.append("file", file);
  await request("/api/documents", { method: "POST", body });
}

export async function deleteDocument(path: string): Promise<void> {
  const encoded = path.split("/").map(encodeURIComponent).join("/");
  await request(`/api/documents/${encoded}`, { method: "DELETE" });
}

export async function rebuildIndex(captionImages: boolean): Promise<void> {
  await request("/api/index/rebuild", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ caption_images: captionImages }),
  });
}

export interface Exchange {
  question: string;
  answer: string;
}

/** Sends a question with the chat so far, and yields the agent's steps, then its answer or an error. */
export async function* askAgent(
  message: string,
  history: Exchange[],
  captionImages: boolean,
  signal: AbortSignal,
): AsyncGenerator<ChatEvent> {
  const response = await request("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history, caption_images: captionImages }),
    signal,
  });
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();

  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      if (line) yield JSON.parse(line) as ChatEvent;
    }
  }
}
