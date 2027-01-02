import { useCallback, useEffect, useRef, useState } from "react";
import {
  askAgent,
  getDocuments,
  getStatus,
  UnreachableError,
  type ChatEvent,
  type LibraryDocument,
  type Status,
} from "./api";
import { Composer } from "./Composer";
import { Library } from "./Library";
import { Turn, type TurnData } from "./Turn";

const EXAMPLES = [
  "Fetch the latest arXiv papers on O-RAN energy saving and summarize them.",
  "Fetch 3GPP TS 38.331 for Release 18 and explain RRC connection re-establishment.",
  "Which documents in my library describe the E2 interface?",
];

// The server keeps to the same limit, because each exchange costs tokens again
const MAX_HISTORY = 5;

const WIDE_SCREEN = "(min-width: 900px)";

function useWideScreen(): boolean {
  const [wide, setWide] = useState(() => matchMedia(WIDE_SCREEN).matches);
  useEffect(() => {
    const query = matchMedia(WIDE_SCREEN);
    const update = () => setWide(query.matches);
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);
  return wide;
}

function applyEvent(turn: TurnData, event: ChatEvent): TurnData {
  switch (event.type) {
    case "tool_call":
      return {
        ...turn,
        steps: [
          ...turn.steps,
          { id: event.id, tool: event.name, args: event.args, state: "running" },
        ],
      };
    case "progress":
      return { ...turn, progress: event.text };
    case "tool_result":
      return {
        ...turn,
        progress: undefined,
        steps: turn.steps.map((step) =>
          step.id === event.id
            ? { ...step, state: event.failed ? "failed" : "done", output: event.output }
            : step,
        ),
      };
    case "answer":
      return { ...turn, state: "done", answer: event.text };
    case "error":
      return { ...turn, state: "error", error: event.message };
  }
}

/** Ends a turn that got no answer, so no step is left looking active. */
function endTurn(turn: TurnData, state: "error" | "stopped", error?: string): TurnData {
  return {
    ...turn,
    state,
    error,
    steps: turn.steps.filter((step) => step.state !== "running"),
  };
}

export function App() {
  const [status, setStatus] = useState<Status | null>(null);
  const [documents, setDocuments] = useState<LibraryDocument[] | null>(null);
  const [documentsError, setDocumentsError] = useState<string | null>(null);
  const [turns, setTurns] = useState<TurnData[]>([]);
  const [draft, setDraft] = useState("");
  const [captionImages, setCaptionImages] = useState(false);
  const wide = useWideScreen();

  const nextId = useRef(1);
  const abort = useRef<AbortController | null>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const libraryDialog = useRef<HTMLDialogElement>(null);
  const lastTurn = useRef<HTMLDivElement>(null);

  const running = turns.at(-1)?.state === "running";
  const ready = status?.ready === true;

  const loadStatus = useCallback(async () => {
    setStatus(null);
    try {
      setStatus(await getStatus());
    } catch (error) {
      setStatus({
        ready: false,
        error: (error as Error).message,
        unreachable: error instanceof UnreachableError,
      });
    }
  }, []);

  const loadDocuments = useCallback(async () => {
    try {
      setDocuments(await getDocuments());
      setDocumentsError(null);
    } catch (error) {
      setDocumentsError((error as Error).message);
    }
  }, []);

  useEffect(() => {
    void loadStatus();
    void loadDocuments();
  }, [loadStatus, loadDocuments]);

  useEffect(() => {
    lastTurn.current?.scrollIntoView({ block: "start" });
  }, [turns.length]);

  async function ask(question: string) {
    const id = nextId.current++;
    const controller = new AbortController();
    abort.current = controller;
    const update = (change: (turn: TurnData) => TurnData) =>
      setTurns((all) => all.map((turn) => (turn.id === id ? change(turn) : turn)));

    const history = turns
      .flatMap(({ question, answer }) => (answer ? [{ question, answer }] : []))
      .slice(-MAX_HISTORY);

    setTurns((all) => [...all, { id, question, steps: [], state: "running" }]);
    try {
      const events = askAgent(question, history, captionImages, controller.signal);
      for await (const event of events) {
        update((turn) => applyEvent(turn, event));
        if (event.type === "tool_result") void loadDocuments();
      }
      update((turn) =>
        turn.state === "running"
          ? endTurn(turn, "error", "The connection closed before an answer arrived.")
          : turn,
      );
    } catch (error) {
      update((turn) =>
        controller.signal.aborted
          ? endTurn(turn, "stopped")
          : endTurn(turn, "error", (error as Error).message),
      );
    }
  }

  function submitDraft() {
    void ask(draft.trim());
    setDraft("");
  }

  function startNewChat() {
    abort.current?.abort();
    setTurns([]);
    input.current?.focus();
  }

  const library = (
    <Library
      documents={documents}
      loadError={documentsError}
      onReload={loadDocuments}
      captionImages={captionImages}
      onCaptionImagesChange={setCaptionImages}
      agentRunning={running}
    />
  );
  const libraryTitle = documents ? `Library (${documents.length})` : "Library";

  return (
    <div className="app">
      <header className="top-bar">
        <h1>O-RAN Research Agent</h1>
        <div className="top-actions">
          {!wide && (
            <button type="button" onClick={() => libraryDialog.current?.showModal()}>
              Library
            </button>
          )}
          <button type="button" disabled={turns.length === 0} onClick={startNewChat}>
            New chat
          </button>
        </div>
      </header>

      <main className="chat">
        <div className="conversation">
          {status === null && (
            <p className="connecting" role="status">
              Connecting to the agent.
            </p>
          )}
          {status?.error && (
            <div className="notice notice-error" role="alert">
              {status.unreachable ? (
                <p>{status.error}</p>
              ) : (
                <p>
                  <strong>The agent can't start.</strong> {status.error} After changing{" "}
                  <code>.env</code>, restart the API server.
                </p>
              )}
              <button type="button" onClick={() => void loadStatus()}>
                Check again
              </button>
            </div>
          )}

          {turns.length === 0 ? (
            <section className="intro">
              <h2>What do you need to look up?</h2>
              <p>
                The agent searches the documents in your library. If they don't cover the
                question, it can fetch papers and specifications from arXiv, 3GPP, the O-RAN
                Alliance, OpenAirInterface and OpenAlex.
              </p>
              <h3 id="examples">Start from an example</h3>
              <ul className="examples" aria-labelledby="examples">
                {EXAMPLES.map((example) => (
                  <li key={example}>
                    <button
                      type="button"
                      onClick={() => {
                        setDraft(example);
                        input.current?.focus();
                      }}
                    >
                      {example}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ) : (
            turns.map((turn, index) => (
              <div key={turn.id} ref={index === turns.length - 1 ? lastTurn : undefined}>
                <Turn
                  turn={turn}
                  canRetry={ready && !running}
                  onRetry={(question) => void ask(question)}
                />
              </div>
            ))
          )}
        </div>

        <Composer
          value={draft}
          onChange={setDraft}
          onSubmit={submitDraft}
          onStop={() => abort.current?.abort()}
          running={running}
          ready={ready}
          inputRef={input}
        />
      </main>

      {wide ? (
        <aside className="library-panel" aria-labelledby="library-title">
          <h2 id="library-title">{libraryTitle}</h2>
          {library}
        </aside>
      ) : (
        <dialog ref={libraryDialog} className="library-dialog" aria-labelledby="library-title">
          <div className="dialog-header">
            <h2 id="library-title">{libraryTitle}</h2>
            <button type="button" onClick={() => libraryDialog.current?.close()}>
              Close
            </button>
          </div>
          {library}
        </dialog>
      )}
    </div>
  );
}
