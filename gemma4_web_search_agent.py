#!/usr/bin/env python3
"""Minimal web-search agent for local Gemma 4 via Ollama.

This script keeps the model local (`gemma4:31b` by default) and only uses
Ollama's hosted web-search/fetch APIs as external tools.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any


LOCAL_CHAT_URL = os.environ.get("OLLAMA_LOCAL_CHAT_URL", "http://127.0.0.1:11434/api/chat")
WEB_SEARCH_URL = "https://ollama.com/api/web_search"
WEB_FETCH_URL = "https://ollama.com/api/web_fetch"
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "gemma4:31b")
DEFAULT_MAX_STEPS = 6
FETCH_CONTENT_LIMIT = 8000


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for current information and return relevant results.",
            "parameters": {
                "type": "object",
                "required": ["query"],
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query string.",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum results to return. Use 3 to 5 unless more are needed.",
                        "default": 3,
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_fetch",
            "description": "Fetch a web page by URL and return readable page content.",
            "parameters": {
                "type": "object",
                "required": ["url"],
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "Absolute URL to fetch.",
                    }
                },
            },
        },
    },
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a local Gemma 4 model with Ollama web_search/web_fetch tools."
    )
    parser.add_argument("question", help="Question to ask the model.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Local model name (default: {DEFAULT_MODEL})")
    parser.add_argument("--max-steps", type=int, default=DEFAULT_MAX_STEPS, help="Maximum tool-calling steps.")
    parser.add_argument(
        "--search-results",
        type=int,
        default=3,
        help="Default max search results when the model omits max_results.",
    )
    parser.add_argument(
        "--show-tool-output",
        action="store_true",
        help="Print tool payload previews as the agent runs.",
    )
    return parser.parse_args()


def post_json(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    request_headers = {"Content-Type": "application/json"}
    if headers:
        request_headers.update(headers)

    request = urllib.request.Request(url, data=body, headers=request_headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Request to {url} failed: {exc}") from exc


def require_api_key() -> str:
    api_key = os.environ.get("OLLAMA_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OLLAMA_API_KEY is not set. Create an API key in your Ollama account and export it first."
        )
    return api_key


def web_search(query: str, max_results: int) -> dict[str, Any]:
    api_key = require_api_key()
    return post_json(
        WEB_SEARCH_URL,
        {"query": query, "max_results": max_results},
        headers={"Authorization": f"Bearer {api_key}"},
    )


def web_fetch(url: str) -> dict[str, Any]:
    api_key = require_api_key()
    result = post_json(
        WEB_FETCH_URL,
        {"url": url},
        headers={"Authorization": f"Bearer {api_key}"},
    )
    content = result.get("content", "")
    if isinstance(content, str) and len(content) > FETCH_CONTENT_LIMIT:
        result["content"] = content[:FETCH_CONTENT_LIMIT] + "\n\n[truncated]"
    return result


def local_chat(model: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
    payload = {
        "model": model,
        "stream": False,
        "think": False,
        "messages": messages,
        "tools": TOOLS,
    }
    return post_json(LOCAL_CHAT_URL, payload)


def compact_json(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def preview_text(text: str, limit: int = 400) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "...[truncated]"


def make_system_prompt() -> str:
    return (
        "You are a local Gemma 4 assistant using external web tools. "
        "Use web_search for current or uncertain facts. "
        "Use web_fetch when a search result needs deeper reading. "
        "Do not invent sources. In the final answer, cite URLs plainly."
    )


def run_agent(args: argparse.Namespace) -> int:
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": make_system_prompt()},
        {"role": "user", "content": args.question},
    ]

    for step in range(1, args.max_steps + 1):
        response = local_chat(args.model, messages)
        message = response.get("message", {})
        assistant_message = {
            "role": "assistant",
            "content": message.get("content", ""),
        }
        if message.get("tool_calls"):
            assistant_message["tool_calls"] = message["tool_calls"]
        messages.append(assistant_message)

        tool_calls = message.get("tool_calls") or []
        if not tool_calls:
            print(message.get("content", "").strip())
            return 0

        for tool_call in tool_calls:
            function = tool_call.get("function", {})
            name = function.get("name")
            raw_args = function.get("arguments", {})
            if isinstance(raw_args, str):
                try:
                    raw_args = json.loads(raw_args)
                except json.JSONDecodeError:
                    raw_args = {}

            if name == "web_search":
                query = raw_args.get("query", "").strip()
                max_results = int(raw_args.get("max_results", args.search_results))
                result = web_search(query=query, max_results=max_results)
            elif name == "web_fetch":
                url = raw_args.get("url", "").strip()
                result = web_fetch(url=url)
            else:
                result = {"error": f"Unsupported tool: {name}"}

            if args.show_tool_output:
                print(f"[step {step}] tool={name}")
                print(preview_text(json.dumps(result, ensure_ascii=False, indent=2)))

            messages.append(
                {
                    "role": "tool",
                    "tool_name": name or "unknown_tool",
                    "content": compact_json(result),
                }
            )

    print("Agent stopped before reaching a final answer.", file=sys.stderr)
    return 1


def main() -> int:
    args = parse_args()
    try:
        return run_agent(args)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except Exception as exc:  # pragma: no cover - top-level error reporting
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
