"""HTTP API for the chat interface. Serves the built frontend when web/dist exists."""

import asyncio
import itertools
import json
import os
import shutil
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from llama_index.core.agent.workflow import ToolCall, ToolCallResult
from llama_index.core.llms import ChatMessage
from mcp.types import CallToolResult
from pydantic import BaseModel, Field

from agent_engine import create_agent
from rag.index import (
    DATA_DIR,
    SUPPORTED_SUFFIXES,
    build_metadata,
    delete_document,
    get_index,
    scan_files,
)
from rag.job import IndexJob, current_job

WEB_DIST = Path(__file__).resolve().parent.parent / "web" / "dist"

# Tool output is shown as a preview, not in full
OUTPUT_PREVIEW_CHARS = 1200

# Earlier exchanges are sent to Gemini with every question, so each one costs tokens
MAX_HISTORY = 5

app = FastAPI(title="O-RAN Research Agent")

_agent = None
_agent_lock = asyncio.Lock()
_background_tasks = set()


class Exchange(BaseModel):
    question: str
    answer: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    history: list[Exchange] = []
    caption_images: bool = False


class RebuildRequest(BaseModel):
    caption_images: bool = False


def error_text(error: Exception) -> str:
    """Gemini errors carry a readable message. Their string form is a raw dict."""
    return getattr(error, "message", None) or str(error) or type(error).__name__


async def get_agent():
    """Creates the agent on first use. A failed attempt is retried on the next call."""
    global _agent
    async with _agent_lock:
        if _agent is None:
            _agent = await create_agent()
        return _agent


@app.get("/api/status")
async def status():
    try:
        await get_agent()
    except Exception as e:
        return {"ready": False, "error": error_text(e)}
    return {"ready": True, "error": None}


@app.get("/api/documents")
def list_documents():
    documents = []
    for rel_path, (_, size) in scan_files().items():
        meta = build_metadata(rel_path)
        documents.append(
            {
                "path": rel_path,
                "name": meta["source_file"],
                "source": meta["source_org"],
                "size": size,
            }
        )
    return documents


@app.post("/api/documents", status_code=201)
def upload_document(file: UploadFile):
    # Keep only the last path component so an upload cannot leave the data directory
    name = Path((file.filename or "").replace("\\", "/")).name
    if Path(name).suffix.lower() not in SUPPORTED_SUFFIXES:
        raise HTTPException(415, "Only PDF, DOCX and Markdown files are supported.")

    target = DATA_DIR / name
    try:
        with open(target, "xb") as f:
            shutil.copyfileobj(file.file, f)
    except FileExistsError:
        raise HTTPException(409, "A file with this name is already in the library.")
    return {"path": name}


@app.delete("/api/documents/{path:path}", status_code=204)
def remove_document(path: str):
    try:
        delete_document(path)
    except FileNotFoundError:
        raise HTTPException(404, "This document is no longer in the library.")


@app.post("/api/index/rebuild")
async def rebuild_index(request: RebuildRequest):
    job = IndexJob(caption_images=request.caption_images)
    current_job.set(job)
    try:
        await asyncio.to_thread(get_index, force_rebuild=True)
    except Exception as e:
        raise HTTPException(500, error_text(e))
    finally:
        # Ends the thread if the server shuts down during a rebuild
        job.cancel()
    return {"ok": True}


def read_tool_output(tool_output):
    """Returns a tool's output as readable text, and whether the tool failed."""
    text, failed = tool_output.content, tool_output.is_error

    # Crawlers run over MCP, whose results hold one text block per downloaded file
    raw = tool_output.raw_output
    if isinstance(raw, CallToolResult):
        text = "\n".join(block.text for block in raw.content if hasattr(block, "text"))
        failed = failed or bool(raw.is_error)
        text = text.replace(f"{DATA_DIR}{os.sep}", "") or "No files were downloaded."

    return text[:OUTPUT_PREVIEW_CHARS], failed or text.startswith("Error")


async def run_agent(message: str, history: list[Exchange], caption_images: bool):
    """
    Yields one JSON object per line: tool calls, indexing progress and tool results,
    then an answer or error.
    """
    events = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def report_progress(text):
        # Called from the indexing thread
        loop.call_soon_threadsafe(events.put_nowait, {"type": "progress", "text": text})

    job = IndexJob(report_progress, caption_images)
    handler = None
    step_ids = itertools.count(1)
    running_steps = []
    chat_history = [
        ChatMessage(role=role, content=content)
        for exchange in history[-MAX_HISTORY:]
        for role, content in (
            ("user", exchange.question),
            ("assistant", exchange.answer),
        )
    ]

    async def run():
        nonlocal handler
        current_job.set(job)
        try:
            agent = await get_agent()
            handler = agent.run(user_msg=message, chat_history=chat_history)
            async for event in handler.stream_events():
                # ToolCallResult is checked first in case it ever subclasses ToolCall
                if isinstance(event, ToolCallResult):
                    output, failed = read_tool_output(event.tool_output)
                    step = next(
                        step
                        for step in running_steps
                        if step[1:] == (event.tool_id, event.tool_kwargs)
                    )
                    running_steps.remove(step)
                    await events.put(
                        {
                            "type": "tool_result",
                            "id": step[0],
                            "output": output,
                            "failed": failed,
                        }
                    )
                elif isinstance(event, ToolCall):
                    # The tool ID is only the tool's name if Gemini sends no call ID,
                    # so it can repeat within one answer
                    step_id = f"step-{next(step_ids)}"
                    running_steps.append((step_id, event.tool_id, event.tool_kwargs))
                    await events.put(
                        {
                            "type": "tool_call",
                            "id": step_id,
                            "name": event.tool_name,
                            "args": event.tool_kwargs,
                        }
                    )
            await events.put({"type": "answer", "text": str(await handler)})
        except Exception as e:
            await events.put({"type": "error", "message": error_text(e)})

    runner = asyncio.create_task(run())
    try:
        while True:
            event = await events.get()
            yield json.dumps(event) + "\n"
            if event["type"] in ("answer", "error"):
                break
    finally:
        # Also reached when the client disconnects, for example by pressing Stop
        job.cancel()
        runner.cancel()
        if handler is not None and not handler.done():
            task = asyncio.create_task(handler.cancel_run())
            _background_tasks.add(task)
            task.add_done_callback(_background_tasks.discard)


@app.post("/api/chat")
async def chat(request: ChatRequest):
    return StreamingResponse(
        run_agent(request.message, request.history, request.caption_images),
        media_type="application/x-ndjson",
    )


if WEB_DIST.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")

if __name__ == "__main__":
    # Without a limit, Ctrl+C would wait for an open chat to finish
    uvicorn.run(app, host="127.0.0.1", port=8000, timeout_graceful_shutdown=2)
