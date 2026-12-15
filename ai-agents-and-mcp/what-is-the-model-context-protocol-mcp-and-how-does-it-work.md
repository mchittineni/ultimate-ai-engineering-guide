---
title: "What is the Model Context Protocol (MCP) and how does it work?"
id: 5
category: "AI Agents and MCP"
difficulty: "Intermediate"
tags:
  - ai-engineering
  - ai-agents-and-mcp
  - interview-questions
---

# What is the Model Context Protocol (MCP) and how does it work?

**Short answer:** Model Context Protocol (MCP) is an open standard client-server architecture developed by Anthropic that standardizes how AI applications (clients) connect to external datasets, context sources, and operational tools (servers) over standard JSON-RPC 2.0 transports.

## Detail

Before MCP, connecting AI applications or coding assistants to external systems (e.g., GitHub, Postgres, Jira, Google Drive) required building custom, proprietary integrations for every individual tool and model host. Every new application had to re-implement tool definitions, authentication, and context streaming.

MCP replaces $M \times N$ custom integrations with a clean client-server interface:

```text
┌────────────────────────────────┐
│           MCP Client           │
│   (e.g., Claude Desktop, IDE)  │
└───────────────┬────────────────┘
                │ JSON-RPC 2.0 (stdio / Streamable HTTP)
                ▼
┌────────────────────────────────┐
│           MCP Server           │
│ (Postgres, GitHub, Slack, etc) │
└────────────────────────────────┘
```

### Core MCP Primitives

MCP defines three primary capabilities exposed by servers to clients:

1. **Resources:** Read-only data items exposed by the server (e.g., database schemas, file contents, log streams) attached to a URI.
2. **Prompts:** Pre-configured prompt templates and multi-step workflows exposed by the server for standard operations.
3. **Tools:** Executable functions exposed by the server that the LLM can invoke to perform side-effects (e.g., create a GitHub PR, execute a query, post a message).

### Transport Layer

MCP defines two standard transports:

- **`stdio`:** Standard Input/Output communication, ideal for local processes (e.g., local CLI tools, desktop tools).
- **Streamable HTTP:** A single HTTP endpoint accepting `POST` for client-to-server messages, which may optionally upgrade its response to an SSE stream for server-to-client messages.

Know the history, because plenty of older material and tutorials still teach the older shape: the original spec paired `POST` with a **separate long-lived SSE endpoint**. The 2025-03-26 revision replaced that with Streamable HTTP and deprecated the standalone HTTP+SSE transport, because holding one connection open per session made remote servers awkward to scale and to resume.

## Example

Conceptual implementation of a FastMCP Server in Python:

```python
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP Server named "DatabaseExplorer"
mcp = FastMCP("DatabaseExplorer")

@mcp.tool()
def execute_sql_query(query: str) -> str:
    """Executes a read-only SQL query against the customer database."""
    # Sanitize and run query
    if "DROP" in query.upper() or "DELETE" in query.upper():
        return "Error: Read-only access permitted."
    return f"Query Results for '{query}': [{'id': 1, 'status': 'active'}]"

@mcp.resource("schema://main")
def get_database_schema() -> str:
    """Exposes database table definitions as a context resource."""
    return "TABLE users (id INT, email VARCHAR, created_at TIMESTAMP);"

if __name__ == "__main__":
    mcp.run(transport="stdio")
```

## Interview tips

- Emphasize that MCP decouples tool execution from model runtime: the AI host doesn't need to know how to connect to Postgres; it just speaks MCP to the server.
- Mention security & human-in-the-loop: MCP clients act as security boundary enforcement points, prompting the human user to approve destructive tool invocations before sending JSON-RPC execution payloads.

<!-- RELATED:START -->

## Related Concepts

- [[How to audit and secure Model Context Protocol (MCP) servers against unauthorized tool invocation?]] (`#190`): [How to audit and secure Model Context Protocol (MCP) servers against unauthorized tool invocation?](../ai-safety-and-governance/how-to-audit-and-secure-model-context-protocol-mcp-servers-against-unauthorized-tool-invocation.md)
- [[What is Server-Sent Events (SSE) streaming for LLM responses?]] (`#31`): [What is Server-Sent Events (SSE) streaming for LLM responses?](../ai-system-design/what-is-server-sent-events-sse-streaming-for-llm-responses.md)
- [[How does LLM tool use and function calling work?]] (`#24`): [How does LLM tool use and function calling work?](../ai-agents-and-mcp/how-does-llm-tool-use-and-function-calling-work.md)

<!-- RELATED:END -->

---

[⬅ Back to AI Agents and MCP](./README.md) · [All topics](../README.md)
