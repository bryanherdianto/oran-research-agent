import streamlit as st
import asyncio
import sys
import os
import nest_asyncio
from agent_engine import create_agent

# Initialize nest_asyncio to allow nested event loops in Streamlit
nest_asyncio.apply()

# Ensure the 'main' directory is in sys.path so imports work
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

# Page Config
st.set_page_config(page_title="Literature Review Agent", page_icon="📡", layout="wide")

# Custom CSS for aesthetics
st.markdown(
    """
    <style>
        .stChatMessage {
            border-radius: 10px;
            padding: 10px;
        }
        .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
            color: #2e86c1;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📡 6G/O-RAN Researcher Agent")
st.markdown("Powered by **Ollama**, **RAG**, and **MCP**")

# Initialize Session State
if "messages" not in st.session_state:
    st.session_state.messages = []
if "rebuild_pending" not in st.session_state:
    st.session_state.rebuild_pending = False


@st.cache_resource
def get_agent_instance(force_rebuild: bool = False):
    if force_rebuild:
        os.environ["REBUILD_INDEX"] = "true"
    else:
        os.environ.pop("REBUILD_INDEX", None)

    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    agent = loop.run_until_complete(create_agent())
    return agent


with st.spinner("Initializing Agent and Tools..."):
    try:
        # Check if we should force rebuild based on a session state flag
        if st.session_state.get("rebuild_pending", False):
            agent = get_agent_instance(force_rebuild=True)
            st.session_state["rebuild_pending"] = False
        else:
            agent = get_agent_instance(force_rebuild=False)
    except Exception as e:
        st.error(f"Failed to initialize agent: {e}")
        st.stop()


# Sidebar
with st.sidebar:
    st.header("Configuration")
    st.divider()

    st.subheader("Knowledge Management")
    fast_mode = st.checkbox(
        "Fast Ingestion",
        value=False,
        help="Skips image processing for faster indexing. Recommended for documents with many images.",
    )
    if fast_mode:
        os.environ["SKIP_IMAGES"] = "true"
    else:
        os.environ["SKIP_IMAGES"] = "false"

    uploaded_files = st.file_uploader(
        "Upload your documents", type=["pdf", "docx", "md"], accept_multiple_files=True
    )

    if uploaded_files:
        upload_dir = os.path.join(current_dir, "rag", "data")
        os.makedirs(upload_dir, exist_ok=True)

        new_files_added = False
        for uploaded_file in uploaded_files:
            file_path = os.path.join(upload_dir, uploaded_file.name)
            if not os.path.exists(file_path):
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                st.toast(f"Saved {uploaded_file.name}")
                new_files_added = True

        if new_files_added:
            st.info("New files detected. Rebuilding index...")
            st.session_state["rebuild_pending"] = True
            get_agent_instance.clear()
            st.rerun()
    st.divider()

    st.subheader("System Actions")
    if st.button("Force Rebuild Index", use_container_width=True):
        st.session_state["rebuild_pending"] = True
        get_agent_instance.clear()
        st.rerun()

    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# Display Chat History
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat Input
if prompt := st.chat_input("Ask about O-RAN, 3GPP specs, or recent papers..."):
    # Add user message to history
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        status_container = st.status("Thinking and Researching...", expanded=True)

        try:

            async def run_query():
                # ReActAgent is a Workflow, so it returns a handler
                handler = agent.run(user_msg=prompt)

                # Iterate through events for real-time progress
                async for event in handler.stream_events():
                    # We check event types by string to avoid complex imports
                    event_type = type(event).__name__

                    if "ToolCallEvent" in event_type:
                        tool_name = getattr(event, "tool_name", "a tool")
                        status_container.update(label=f"Calling Tool: {tool_name}...")
                        status_container.write(
                            f"**Action:** Calling `{tool_name}` with parameters: `{getattr(event, 'tool_kwargs', '{}')}`"
                        )

                    elif "ToolOutputEvent" in event_type:
                        tool_name = getattr(event, "tool_name", "a tool")
                        status_container.write(f"Tool `{tool_name}` returned data.")

                    elif "ActionExecutedEvent" in event_type:
                        # This happens when the LLM finishes reasoning a step
                        status_container.write("Synthesizing information...")

                # Wait for the final result
                return await handler

            # Execute async workflow in a way that's stable for Streamlit
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            response = loop.run_until_complete(run_query())
            full_response = str(response)

            # Update status to finished
            status_container.update(
                label="Research Complete", state="complete", expanded=False
            )
            message_placeholder.markdown(full_response)

        except Exception as e:
            full_response = f"**Error:** {str(e)}"
            message_placeholder.error(full_response)

        # Add assistant message to history
        st.session_state.messages.append(
            {"role": "assistant", "content": full_response}
        )
