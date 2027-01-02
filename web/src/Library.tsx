import { useId, useRef, useState } from "react";
import {
  deleteDocument,
  rebuildIndex,
  uploadDocument,
  type LibraryDocument,
} from "./api";

interface LibraryProps {
  documents: LibraryDocument[] | null;
  loadError: string | null;
  onReload: () => Promise<void>;
  captionImages: boolean;
  onCaptionImagesChange: (value: boolean) => void;
  agentRunning: boolean;
}

type Message = { text: string; failed: boolean };

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export function Library(props: LibraryProps) {
  const { documents, loadError, onReload, captionImages, onCaptionImagesChange, agentRunning } =
    props;
  const [busy, setBusy] = useState<"upload" | "rebuild" | "delete" | null>(null);
  const [toDelete, setToDelete] = useState<LibraryDocument | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const fileInput = useRef<HTMLInputElement>(null);
  const confirmDialog = useRef<HTMLDialogElement>(null);
  const deleteDialog = useRef<HTMLDialogElement>(null);
  const uploadButton = useRef<HTMLButtonElement>(null);
  const captionId = useId();
  const deleteId = useId();
  const confirmId = useId();

  async function handleFiles(files: File[]) {
    if (files.length === 0) return;
    setBusy("upload");
    setMessages([]);
    const results: Message[] = [];
    for (const file of files) {
      try {
        await uploadDocument(file);
        results.push({ text: `Added ${file.name}.`, failed: false });
      } catch (error) {
        results.push({ text: `${file.name}: ${(error as Error).message}`, failed: true });
      }
    }
    await onReload();
    setMessages(results);
    setBusy(null);
  }

  async function handleDelete(document: LibraryDocument) {
    deleteDialog.current?.close();
    setBusy("delete");
    setMessages([]);
    try {
      await deleteDocument(document.path);
      setMessages([{ text: `Deleted ${document.name}.`, failed: false }]);
    } catch (error) {
      setMessages([{ text: (error as Error).message, failed: true }]);
    }
    await onReload();
    setBusy(null);
    // The button that opened the dialog is gone, so give keyboard focus a new home
    uploadButton.current?.focus();
  }

  async function handleRebuild() {
    confirmDialog.current?.close();
    setBusy("rebuild");
    setMessages([]);
    try {
      await rebuildIndex(captionImages);
      setMessages([{ text: "Index rebuilt.", failed: false }]);
    } catch (error) {
      setMessages([{ text: (error as Error).message, failed: true }]);
    }
    setBusy(null);
  }

  return (
    <div className="library">
      <div className="library-actions">
        <button
          ref={uploadButton}
          type="button"
          aria-disabled={busy !== null}
          onClick={() => busy === null && fileInput.current?.click()}
        >
          {busy === "upload" ? "Uploading" : "Upload files"}
        </button>
        <input
          ref={fileInput}
          type="file"
          hidden
          multiple
          accept=".pdf,.docx,.md"
          aria-label="Upload PDF, DOCX or Markdown files"
          onChange={(event) => {
            void handleFiles([...(event.target.files ?? [])]);
            event.target.value = "";
          }}
        />
        <p className="hint">PDF, DOCX or Markdown. New files are indexed on your next question.</p>
      </div>

      <div role="status" className="library-messages">
        {busy === "rebuild" && <p>Rebuilding the index. This can take several minutes.</p>}
        {messages.map((message) => (
          <p key={message.text} className={message.failed ? "error-text" : undefined}>
            {message.text}
          </p>
        ))}
      </div>

      {loadError ? (
        <div className="notice notice-error" role="alert">
          <p>{loadError}</p>
          <button type="button" onClick={() => void onReload()}>
            Load again
          </button>
        </div>
      ) : documents === null ? (
        <p className="hint">Loading documents.</p>
      ) : documents.length === 0 ? (
        <p className="library-empty">
          No documents yet. Upload your own, or ask the agent to fetch a paper or
          specification.
        </p>
      ) : (
        <ul className="documents">
          {documents.map((document) => (
            <li key={document.path}>
              <span className="document-name">{document.name}</span>
              <div className="document-footer">
                <span className="document-meta">
                  {document.source === "Unknown" ? "Uploaded" : document.source},{" "}
                  {formatSize(document.size)}
                </span>
                <button
                  type="button"
                  className="destructive"
                  aria-label={`Delete ${document.name}`}
                  disabled={busy !== null || agentRunning}
                  onClick={() => {
                    setToDelete(document);
                    deleteDialog.current?.showModal();
                  }}
                >
                  Delete
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      <div className="library-settings">
        <label className="switch-row" htmlFor={captionId}>
          <span>Caption diagrams</span>
          <input
            id={captionId}
            type="checkbox"
            role="switch"
            checked={captionImages}
            onChange={(event) => onCaptionImagesChange(event.target.checked)}
            aria-describedby={`${captionId}-hint`}
          />
        </label>
        <p id={`${captionId}-hint`} className="hint">
          Makes diagrams in new PDFs searchable. Uses one paid Gemini request per diagram,
          which can be hundreds for a long document.
        </p>
        <button
          type="button"
          disabled={busy !== null || agentRunning || !documents?.length}
          onClick={() => confirmDialog.current?.showModal()}
        >
          {busy === "rebuild" ? "Rebuilding" : "Rebuild index"}
        </button>
      </div>

      <dialog ref={deleteDialog} className="confirm" aria-labelledby={deleteId}>
        <h2 id={deleteId}>Delete this document?</h2>
        <p className="document-name">{toDelete?.name}</p>
        <p>
          The file is permanently deleted from your library folder, and the agent can no
          longer search it.
        </p>
        <div className="confirm-actions">
          <button type="button" onClick={() => deleteDialog.current?.close()}>
            Keep document
          </button>
          <button
            type="button"
            className="destructive"
            onClick={() => toDelete && void handleDelete(toDelete)}
          >
            Delete
          </button>
        </div>
      </dialog>

      <dialog ref={confirmDialog} className="confirm" aria-labelledby={confirmId}>
        <h2 id={confirmId}>Rebuild the whole index?</h2>
        <p>
          Every document is parsed and embedded again, which uses paid Gemini quota.{" "}
          {captionImages
            ? "Caption diagrams is on, so each new diagram also costs one request."
            : "Caption diagrams is off, so new diagrams won't be captioned."}
        </p>
        <div className="confirm-actions">
          <button type="button" onClick={() => confirmDialog.current?.close()}>
            Keep current index
          </button>
          <button type="button" className="primary" onClick={() => void handleRebuild()}>
            Rebuild index
          </button>
        </div>
      </dialog>
    </div>
  );
}
