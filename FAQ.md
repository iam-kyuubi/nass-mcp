# Frequently asked questions

## What is nass-mcp?

nass-mcp is a Model Context Protocol server that gives MCP clients, such
as Claude Desktop and Cursor, deterministic tools for working with Arabic
text. The tools cover tasks such as cleaning, normalising, analysing and
converting Arabic text, and each tool is measured with a benchmark.

## Do I need an API key or a network connection?

No API key is needed for the local tools. The server runs on your own
machine and the tools operate on the text you pass them, so they do not
depend on a hosted service.

## Why use a tool instead of asking the model directly?

Arabic text tasks such as stripping diacritics, normalising letter forms
or counting words have exact answers. A deterministic tool returns the
same result every time and can be tested, while a model may vary between
runs. The benchmarks in this repository measure that difference.

## Which clients can I use it with?

Any client that supports the Model Context Protocol over stdio should
work. The README shows configuration for Claude Desktop and Cursor;
other clients use the same server command in their own MCP settings.

## The server does not appear in my client. What should I check?

First confirm the command in your client configuration runs on its own in
a terminal, and that the Python environment it points to has the package
installed. Then restart the client fully, because most clients only read
MCP configuration at startup. If it still does not appear, check the
client logs for the server name and include that output in an issue.

## How do I report a wrong result?

Open an issue with the exact input text, the tool you called, the output
you received and the output you expected. Small examples are best, and
please remove any private text before posting.
