# Troubleshooting

nass-mcp provides Arabic text tools for MCP clients such as Claude Desktop and Cursor, with measured benchmarks for each tool. This guide lists first checks when a client cannot see the tools or results look wrong.

## Before you report a problem

Check the README for the current install and client configuration steps, then search existing issues. Include your MCP client and version, operating system, Python version, install method, tool name, a short sample input and the exact error text.

## FAQ

### Which MCP clients are supported?

Any client that can run a local MCP server should work, including Claude Desktop and Cursor. Follow the README configuration for your client and restart it after changing the server config.

### Does nass-mcp work offline?

The Arabic text tools run locally once installed. Your MCP client may still need network access for its own model, so separate client connectivity problems from tool errors.

### Why do benchmark numbers differ on my machine?

Benchmarks depend on CPU, Python version, input size and background load. Include those details and the exact benchmark command when you report a large difference.

### Arabic text renders in the wrong order

Check whether the problem is in the tool output or only in how your client renders right to left text. Copy the raw output into a plain text editor and include both views in your report, with private text removed.

## Support

For usage questions, include a minimal sample. For incorrect Arabic output, include the input, expected output and actual output. Do not post private documents or credentials.

## Common problems

### The client does not list nass-mcp tools

Validate the client configuration JSON, confirm the server command points to the installed package, restart the client, and check the client MCP logs for the first startup error.

### The server exits immediately

Run the server command in a terminal, confirm the Python version matches `pyproject.toml`, and reinstall in a clean environment if imports fail.

### A tool returns empty output

Try a short Arabic sample, check for unsupported characters or very long input, and note which tool and options you used.

### Diacritics or normalisation look wrong

State whether you expected diacritics to be kept, removed or added, and include a minimal word or sentence that shows the difference.

### Tests fail locally

Run the failing test file on its own, confirm dependencies are current for the branch, and include the command and first failure in your report.
