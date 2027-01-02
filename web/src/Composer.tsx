import { type KeyboardEvent, type RefObject } from "react";

interface ComposerProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  onStop: () => void;
  running: boolean;
  ready: boolean;
  inputRef: RefObject<HTMLTextAreaElement | null>;
}

export function Composer(props: ComposerProps) {
  const { value, onChange, onSubmit, onStop, running, ready, inputRef } = props;
  const canSubmit = ready && !running && value.trim() !== "";

  function handleKeyDown(event: KeyboardEvent) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      if (canSubmit) onSubmit();
    }
  }

  return (
    <form
      className="composer"
      onSubmit={(event) => {
        event.preventDefault();
        if (canSubmit) onSubmit();
      }}
    >
      <label htmlFor="question">Your question</label>
      <div className="composer-field">
        <textarea
          id="question"
          ref={inputRef}
          rows={1}
          maxLength={8000}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={handleKeyDown}
          aria-describedby="question-hint"
        />
        {running ? (
          <button key="stop" type="button" onClick={onStop}>
            Stop
          </button>
        ) : (
          <button key="ask" type="submit" className="primary" disabled={!canSubmit}>
            Ask
          </button>
        )}
      </div>
      <p id="question-hint" className="hint">
        The agent remembers your last five answered questions until you start a new chat.
        Check answers against the source.
      </p>
    </form>
  );
}
