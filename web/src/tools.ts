const LABELS: Record<string, { running: string; done: string; failed: string }> = {
  query_rag_knowledge_base: {
    running: "Searching the library",
    done: "Searched the library",
    failed: "Library search failed",
  },
  fetch_arxiv_papers: fetchLabel("arXiv"),
  fetch_3gpp_spec: fetchLabel("3GPP"),
  fetch_oran_specs: fetchLabel("the O-RAN Alliance"),
  fetch_oai_docs: fetchLabel("OpenAirInterface"),
  fetch_openalex_papers: fetchLabel("OpenAlex"),
};

function fetchLabel(source: string) {
  return {
    running: `Fetching from ${source}`,
    done: `Fetched from ${source}`,
    failed: `Fetch from ${source} failed`,
  };
}

export type StepState = "running" | "done" | "failed";

export function stepLabel(tool: string, state: StepState): string {
  return LABELS[tool]?.[state] ?? `${tool} (${state})`;
}

/** Turns tool arguments into one line, for example "series 38, spec number 331". */
export function describeArgs(args: Record<string, unknown>): string {
  return Object.entries(args)
    .filter(([, value]) => value !== null && value !== undefined && value !== "")
    .map(([key, value]) => {
      const text = typeof value === "object" ? JSON.stringify(value) : String(value);
      return key === "question" || key === "query"
        ? text
        : `${key.replaceAll("_", " ")} ${text}`;
    })
    .join(", ");
}
