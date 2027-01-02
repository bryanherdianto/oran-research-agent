import { useEffect, useState } from "react";
import Markdown, { type Components } from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import { describeArgs, stepLabel, type StepState } from "./tools";

export interface Step {
  id: string;
  tool: string;
  args: Record<string, unknown>;
  state: StepState;
  output?: string;
}

export interface TurnData {
  id: number;
  question: string;
  steps: Step[];
  state: "running" | "done" | "error" | "stopped";
  progress?: string;
  answer?: string;
  error?: string;
}

// Images are dropped because a fetched document could use one to leak data to a remote server.
const markdownComponents: Components = {
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noreferrer">
      {children}
    </a>
  ),
  table: ({ children }) => (
    <div className="table-scroll" tabIndex={0} role="region" aria-label="Table">
      <table>{children}</table>
    </div>
  ),
  span: ({ node, ...props }) =>
    props.className === "katex-display" ? (
      <span {...props} tabIndex={0} role="region" aria-label="Equation" />
    ) : (
      <span {...props} />
    ),
};

const HEADING_TAGS = ["h1", "h2", "h3", "h4", "h5", "h6"] as const;

/** Answers sit under the question's h2, so their highest heading becomes an h3. */
function headingComponents(markdown: string): Components {
  const levels = [...markdown.matchAll(/^(#{1,6}) /gm)].map((match) => match[1]!.length);
  const shift = 3 - Math.min(...levels, 6);
  return Object.fromEntries(
    HEADING_TAGS.map((tag, index) => [
      tag,
      HEADING_TAGS[Math.min(Math.max(index + shift, 2), 5)],
    ]),
  );
}

function Elapsed() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const started = Date.now();
    const timer = setInterval(
      () => setSeconds(Math.floor((Date.now() - started) / 1000)),
      1000,
    );
    return () => clearInterval(timer);
  }, []);
  return <span className="elapsed">{seconds} s</span>;
}

function StepRow({ step }: { step: Step }) {
  const args = describeArgs(step.args);
  return (
    <li className={`step step-${step.state}`}>
      <span className="step-label">{stepLabel(step.tool, step.state)}</span>
      {args && <span className="step-args">{args}</span>}
      {step.output && (
        <details>
          <summary>Show result</summary>
          <pre tabIndex={0}>{step.output}</pre>
        </details>
      )}
    </li>
  );
}

interface TurnProps {
  turn: TurnData;
  canRetry: boolean;
  onRetry: (question: string) => void;
}

export function Turn({ turn, canRetry, onRetry }: TurnProps) {
  const running = turn.state === "running";
  const activeStep = turn.steps.findLast((step) => step.state === "running");
  const activity = activeStep
    ? stepLabel(activeStep.tool, "running")
    : turn.steps.length > 0
      ? "Reading the results"
      : "Planning the search";

  return (
    <article className="turn" aria-busy={running}>
      <h2>{turn.question}</h2>

      {turn.steps.length > 0 && (
        <ol className="steps" aria-label="Steps taken">
          {turn.steps.map((step) => (
            <StepRow key={step.id} step={step} />
          ))}
        </ol>
      )}

      {running && (
        <p className="activity">
          <span role="status">{activity}</span> <Elapsed />
          {turn.progress && <span className="progress">{turn.progress}</span>}
        </p>
      )}

      {turn.answer !== undefined && (
        <div className="answer">
          <Markdown
            remarkPlugins={[remarkGfm, remarkMath]}
            rehypePlugins={[[rehypeKatex, { errorColor: "var(--error-text)" }]]}
            components={{ ...markdownComponents, ...headingComponents(turn.answer) }}
            disallowedElements={["img"]}
          >
            {turn.answer}
          </Markdown>
        </div>
      )}

      {turn.state === "error" && (
        <div className="notice notice-error" role="alert">
          <p>{turn.error}</p>
          <button type="button" disabled={!canRetry} onClick={() => onRetry(turn.question)}>
            Ask again
          </button>
        </div>
      )}

      {turn.state === "stopped" && (
        <div className="notice">
          <p>You stopped this question before it was answered.</p>
          <button type="button" disabled={!canRetry} onClick={() => onRetry(turn.question)}>
            Ask again
          </button>
        </div>
      )}
    </article>
  );
}
