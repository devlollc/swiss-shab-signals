"""Minimal stdio MCP server (JSON-RPC 2.0, newline-delimited). Standard library only.

Tools: list_swiss_company_signals, swiss_signal_counts.
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict
from typing import Any, Dict, Optional, TextIO

from . import __version__
from .client import CANTONS, KINDS, ShabClient, ShabError

PROTOCOL_VERSION = "2025-06-18"
_RO = {"readOnlyHint": True, "openWorldHint": True}

TOOLS = [
    {
        "name": "list_swiss_company_signals",
        "description": (
            "List recent Swiss commercial-register events from the public SHAB (Swiss Official Gazette of Commerce): "
            "new registrations, changes or deletions of companies (AG, SA, GmbH, Sarl, Sagl, cooperatives, foundations), "
            "by canton and date. B2B trigger events. Legal entities only; sole proprietorships and partnerships are dropped. "
            "Returns company name, town, canton, date and a link to the publication. No API key."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "kind": {"type": "string", "enum": sorted(KINDS), "default": "new"},
                "canton": {"type": "string", "description": "Two-letter canton code, e.g. ZH, VD, GE", "enum": sorted(CANTONS)},
                "date_from": {"type": "string", "description": "YYYY-MM-DD"},
                "date_to": {"type": "string", "description": "YYYY-MM-DD"},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
            },
        },
        "annotations": _RO,
    },
    {
        "name": "swiss_signal_counts",
        "description": (
            "Aggregate counts only (no company names) of Swiss commercial-register publications per kind "
            "(new, changed, deleted), optionally per canton, for a date range. Counts include sole proprietorships."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "date_from": {"type": "string", "description": "YYYY-MM-DD"},
                "date_to": {"type": "string", "description": "YYYY-MM-DD"},
                "by_canton": {"type": "boolean", "default": False},
            },
            "required": ["date_from", "date_to"],
        },
        "annotations": _RO,
    },
]


def call_tool(client: ShabClient, name: str, args: Dict[str, Any]) -> Any:
    if name == "list_swiss_company_signals":
        return [asdict(s) for s in client.signals(
            kind=str(args.get("kind") or "new"), canton=args.get("canton") or None,
            date_from=args.get("date_from") or None, date_to=args.get("date_to") or None,
            max_results=int(args.get("max_results") or 20))]
    if name == "swiss_signal_counts":
        return client.summary(str(args.get("date_from") or ""), str(args.get("date_to") or ""), bool(args.get("by_canton")))
    raise KeyError(name)


def handle(client: ShabClient, msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    mid, method = msg.get("id"), msg.get("method")
    if mid is None:
        return None

    def ok(result: Any) -> Dict[str, Any]:
        return {"jsonrpc": "2.0", "id": mid, "result": result}

    def err(code: int, text: str) -> Dict[str, Any]:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": text}}

    if method == "initialize":
        return ok({"protocolVersion": PROTOCOL_VERSION, "capabilities": {"tools": {}},
                   "serverInfo": {"name": "swiss-shab-signals", "version": __version__}})
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS})
    if method == "tools/call":
        params = msg.get("params") or {}
        try:
            data = call_tool(client, params.get("name", ""), params.get("arguments") or {})
        except KeyError:
            return err(-32602, "unknown tool")
        except (ValueError, ShabError) as exc:
            return ok({"content": [{"type": "text", "text": str(exc)}], "isError": True})
        except Exception as exc:  # never leak internals
            return ok({"content": [{"type": "text", "text": type(exc).__name__}], "isError": True})
        return ok({"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]})
    return err(-32601, "method not found")


def serve(client: Optional[ShabClient] = None, stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> None:
    client = client or ShabClient()
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        reply = handle(client, msg)
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()


def main() -> None:
    serve()


if __name__ == "__main__":
    main()
