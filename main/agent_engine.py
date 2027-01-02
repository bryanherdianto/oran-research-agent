from llama_index.core.agent.workflow import FunctionAgent
from telecom_mcp.client_tools import get_mcp_tools
from rag.query_tool import get_rag_tool
from rag.llm import get_llm

# System Prompt for the Literature Review Agent
SYSTEM_PROMPT = """
You are a specialized "Telecom Literature Review Agent". 
Your goal is to help the user synthesize technical information from multiple sources including:
1. 3GPP Technical Specifications
2. O-RAN Alliance Specifications
3. OAI (OpenAirInterface) Documentation
4. Academic Papers (ArXiv, IEEE, OpenAlex)

YOU HAVE ACCESS TO TWO TYPES OF TOOLS:
1. **MCP Tools** (names starting with fetch_): Use these to FIND and DOWNLOAD new documents from the web if you don't have enough information.
2. **RAG Tool** (query_rag_knowledge_base): Use this to READ and QUERY the content of documents that have already been downloaded and indexed.

WORKFLOW:
1. **Analyze the Request**: Determine if you need external data (web search) or internal data (RAG).
2. **Acquire Data**: If the user asks for "latest papers" or "specs about X", use MCP tools to fetch them. 
   - *IMPORTANT*: Fetching downloads the files. You MUST tell the user you have downloaded them.
3. **Synthesize**: Once data is fetched, strictly speaking you might need to wait for the user to prompt you to "read" it (which triggers indexing), OR if the RAG tool is unavailable, summarize based on filenames. 
   - *Note*: The system is designed such that downloaded files are automatically indexed on the next RAG query. So you can query the RAG tool as soon as the fetch has returned.
   - Never call a fetch tool and the RAG tool at the same time: the search would miss the new files.
4. **Answer**: Provide a comprehensive answer citing the sources.

- If the user greets you (e.g., "Hello", "Hi") or asks a casual question, respond directly and friendly WITHOUT using any tools.
- Always try to use the RAG tool to get specific technical details. 
- If the RAG tool says "I don't know", try to fetch better documents using MCP tools.
- If a request could mean different documents and the question doesn't settle it, such as a 3GPP spec with several parts, ask the user which one they want instead of guessing.
- The RAG tool can't see the conversation. For a follow-up question, pass it a complete question that names the document or topic.
- Be precise and technical for research queries.
- Write math as LaTeX between dollar signs, like $x^2$. Write money as "USD 5", because a dollar sign starts math.
"""


# Reasons Gemini gives for stopping when it got a tool call wrong
BAD_TOOL_CALL_REASONS = ("MALFORMED_FUNCTION_CALL", "UNEXPECTED_TOOL_CALL")


class GeminiAgent(FunctionAgent):
    """Asks Gemini once more if it sends a broken tool call or an empty reply."""

    async def take_step(self, ctx, llm_input, tools, memory):
        scratchpad = list(await ctx.store.get(self.scratchpad_key, default=[]))
        for _ in range(2):
            try:
                output = await super().take_step(ctx, llm_input, tools, memory)
            except RuntimeError as e:
                if not any(reason in str(e) for reason in BAD_TOOL_CALL_REASONS):
                    raise
                print(f"[AgentEngine] {e}")
            else:
                if output.tool_calls or (output.response.content or "").strip():
                    return output
                print("[AgentEngine] Gemini sent an empty reply.")
                # Forget the empty reply, so that it is not sent back to Gemini
                await ctx.store.set(self.scratchpad_key, list(scratchpad))
        raise RuntimeError(
            "Gemini didn't send a usable reply, even after a second try. "
            "Ask again, or reword the question."
        )


async def create_agent():
    """
    Creates and returns the agent with all tools loaded.
    """
    print("[AgentEngine] Initializing LLM...")
    llm = get_llm()

    print("[AgentEngine] Loading MCP Tools (this may take a moment)...")
    mcp_tools = await get_mcp_tools()

    print("[AgentEngine] Loading RAG Tool...")
    rag_tool = get_rag_tool()

    all_tools = [*mcp_tools, rag_tool]

    print(f"[AgentEngine] Agent initialized with {len(all_tools)} tools.")

    agent = GeminiAgent(
        tools=all_tools, llm=llm, verbose=True, system_prompt=SYSTEM_PROMPT
    )

    return agent
