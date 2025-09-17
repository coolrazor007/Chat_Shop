"""
Unified utilities for handling thinking tags in LLM responses.
Provides both streaming and non-streaming approaches.
"""
import re
import json
import logging
from typing import Generator, Union
from pathlib import Path

logger = logging.getLogger(__name__)

# Optional environment loading (.env)
try:
    from dotenv import load_dotenv, find_dotenv  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    load_dotenv = None
    find_dotenv = None

def _load_env_optional() -> None:
    """Load .env if available, including fallback to writing_python_packages/.env."""
    if load_dotenv is None:
        return

    # 1) Load nearest .env from current working directory upwards
    try:
        if find_dotenv:
            default_env = find_dotenv(usecwd=True)
            if default_env:
                load_dotenv(default_env, override=False)
    except Exception:
        pass

    # 2) Fallback: try repo-level writing_python_packages/.env relative to CWD or this file
    try:
        candidates = []
        cwd = Path.cwd()
        for p in [cwd, *cwd.parents]:
            candidates.append(p / "writing_python_packages" / ".env")

        here = Path(__file__).resolve()
        for p in [here.parent, *here.parents]:
            candidates.append(p / "writing_python_packages" / ".env")

        seen = set()
        for c in candidates:
            try:
                c = c.resolve()
            except Exception:
                continue
            key = str(c)
            if key in seen:
                continue
            seen.add(key)
            if c.exists():
                load_dotenv(c, override=False)
                break
    except Exception:
        pass

_load_env_optional()


def strip_thinking(text: str) -> str:
    """
    Remove <think>...</think> tags and their content from text.
    This is the non-streaming version for simple text processing.
    Handles both complete and incomplete thinking blocks.
    
    Args:
        text: The text containing potential thinking tags
        
    Returns:
        The text with thinking tags and their content removed
    """
    if not text:
        logger.info("strip_thinking input is empty or falsy: %r", text)
        return text
    
    # First, remove all complete <think>...</think> blocks (case-insensitive)
    # Using DOTALL flag to match across newlines
    cleaned = re.sub(r'<think>.*?</think>', '', text, flags=re.IGNORECASE | re.DOTALL)
    
    # Then, remove any incomplete <think> blocks that go to the end of the string
    # This handles cases where the LLM output was truncated
    cleaned = re.sub(r'<think>.*$', '', cleaned, flags=re.IGNORECASE | re.DOTALL)
    
    # Clean up any extra whitespace that might be left:
    # 1. Replace multiple newlines with a single newline
    cleaned = re.sub(r'\n\s*\n', '\n', cleaned)
    # 2. Replace multiple spaces/tabs with a single space
    cleaned = re.sub(r'[ \t]+', ' ', cleaned)
    # 3. Strip leading/trailing whitespace from each line
    cleaned = "\n".join([line.strip() for line in cleaned.split('\n')])
    # 4. Strip overall leading/trailing whitespace
    cleaned = cleaned.strip()
    
    logger.info("strip_thinking original:\n%s", text)
    logger.info("strip_thinking stripped:\n%s", cleaned)
    
    return cleaned


class ThinkingParser:
    """
    Streaming parser for handling thinking tags in LLM responses.
    Yields structured JSON objects separating thinking content from regular content.
    """
    def __init__(self):
        self.in_thinking_block = False
        self.buffer = ""

    def parse_stream_chunk(self, chunk: str) -> Generator[str, None, None]:
        """
        Parses a single chunk from the LLM stream and yields structured JSON objects.
        
        Args:
            chunk: A chunk of text from the streaming response
            
        Yields:
            JSON strings with structure: {"type": "thinking"|"content", "content": "..."}
        """
        self.buffer += chunk

        while True:
            # Check if we are currently inside a thinking block
            if self.in_thinking_block:
                end_tag_match = re.search(r"</think>", self.buffer, re.IGNORECASE)
                if end_tag_match:
                    # Extract the thinking content
                    thinking_content = self.buffer[:end_tag_match.start()]
                    yield json.dumps({"type": "thinking", "content": thinking_content})

                    # Update buffer and flip state
                    self.buffer = self.buffer[end_tag_match.end():]
                    self.in_thinking_block = False
                else:
                    # Not enough data for a full thinking block, break and wait for more chunks
                    break
            else:
                # We are outside a thinking block, look for the start tag
                start_tag_match = re.search(r"<think>", self.buffer, re.IGNORECASE)
                if start_tag_match:
                    # Extract content before the thinking block
                    content_before = self.buffer[:start_tag_match.start()]
                    if content_before:
                        yield json.dumps({"type": "content", "content": content_before})

                    # Update buffer and flip state
                    self.buffer = self.buffer[start_tag_match.end():]
                    self.in_thinking_block = True
                else:
                    # No start tag found, the rest of the buffer is content
                    if self.buffer:
                         # Don't yield the last chunk if it might be an incomplete tag
                        if len(self.buffer) > 7: # len of "<think>"
                            yield json.dumps({"type": "content", "content": self.buffer})
                            self.buffer = ""
                    break
        
    def process_final_buffer(self) -> Generator[str, None, None]:
        """
        Processes any remaining data in the buffer after the stream ends.
        
        Yields:
            JSON strings with any remaining content
        """
        if self.buffer:
            if self.in_thinking_block:
                 # The stream ended mid-thought. Decide how to handle this.
                 # For now, we'll label it as thinking.
                yield json.dumps({"type": "thinking", "content": self.buffer})
            else:
                yield json.dumps({"type": "content", "content": self.buffer})
            self.buffer = ""


def extract_content_from_parsed_stream(parsed_chunks: list) -> str:
    """
    Helper function to extract only the content (non-thinking) parts from parsed stream chunks.
    
    Args:
        parsed_chunks: List of parsed JSON objects from ThinkingParser
        
    Returns:
        Concatenated content without thinking parts
    """
    content_parts = []
    for chunk_str in parsed_chunks:
        try:
            chunk_data = json.loads(chunk_str)
            if chunk_data.get("type") == "content":
                content_parts.append(chunk_data.get("content", ""))
        except json.JSONDecodeError:
            # If we can't parse it, skip it
            pass
    
    return "".join(content_parts)