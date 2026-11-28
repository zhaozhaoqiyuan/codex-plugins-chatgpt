---
name: context7-docs
description: Use Context7 to find current or version-specific documentation and examples for software libraries, frameworks, SDKs, and APIs.
---

# Context7 documentation

Use the available Context7 MCP tools when an answer depends on library APIs or versions.
Resolve the library with `resolve-library-id` using the actual library name and the user's question.
Use `query-docs` with the resolved `libraryId` and a focused `query`; include the requested version.
When the user provides a Context7 library ID, use it directly.
Base code on returned documentation and preserve useful source links. Do not invent an answer
when the server is unavailable or returns no relevant results; explain the missing evidence.

The public endpoint may impose a quota. If authentication is requested, let the user authorize
their Context7 account or configure their own token; never reuse Codex model credentials.
Client-side token overrides belong in the user's Codex MCP settings or environment, outside
the plugin cache. Installation does not register a paid account or grant service access.
