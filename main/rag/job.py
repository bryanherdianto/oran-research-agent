"""Lets a caller configure, follow and stop indexing that runs in another thread."""

import contextvars
import threading


class IndexingStopped(Exception):
    """Raised inside indexing after its job was cancelled."""


class IndexJob:
    def __init__(self, on_progress=None, caption_images=False):
        # Off unless requested: captioning makes one paid Gemini call per diagram
        self.caption_images = caption_images
        self._cancelled = threading.Event()
        self._on_progress = on_progress

    def cancel(self):
        self._cancelled.set()

    def report(self, text: str):
        """Publishes a progress message. Raises IndexingStopped if the job was cancelled."""
        self.check()
        print(f"[INFO] {text}")
        if self._on_progress:
            self._on_progress(text)

    def check(self):
        if self._cancelled.is_set():
            raise IndexingStopped("Indexing was stopped.")


# Set per request. LlamaIndex copies the context into the thread that runs each tool.
current_job = contextvars.ContextVar("current_job", default=None)


def get_job() -> IndexJob:
    return current_job.get() or IndexJob()
