# Security Policy

nass-mcp provides Arabic text tools through the Model Context Protocol. Because MCP servers are invoked by other applications and may process untrusted text, security reports are welcome.

## Supported versions

Security fixes are applied to the latest code on the `main` branch and to the latest published release, where one exists. Please update to the latest version before reporting a problem, unless the problem prevents you from updating.

## Reporting a vulnerability

Please do not open a public issue for a suspected vulnerability. Report it privately instead:

1. Use GitHub private vulnerability reporting for this repository, if it is enabled under the Security tab.
2. If that is not available, contact the maintainer privately through the contact details on their GitHub profile and ask for a private channel before sharing details.

A useful report includes:

- A clear description of the issue and its impact.
- The affected tool, module, or file, for example a tool under `src/` or the server entry point described in `server.json`.
- Steps to reproduce, including the smallest example input that triggers the issue. Please use made up text rather than private documents.
- Your Python version and how the server was started.
- Any suggested fix, if you have one.

## What to expect

The maintainer will acknowledge the report, investigate, and work on a fix. Please allow a reasonable amount of time for a fix to be prepared before disclosing the issue publicly. Reporters who wish to be credited will be named in the fix commit or release notes.

## Scope notes

- Treat all text passed to the tools as untrusted input. Reports about crashes, excessive resource use, or unexpected file or network access triggered by crafted input are in scope.
- Do not include API keys, tokens, or private Arabic documents in reports, tests, or fixtures. Redact them and use synthetic examples instead.
