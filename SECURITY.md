# Security policy

## Reporting a vulnerability

Report a vulnerability privately through GitHub: open the repository's **Security** tab and choose
**Report a vulnerability**. Please do not open a public issue, discussion or pull request for it.

Say what is affected (the CLI, the MCP server, the console, an agent operation or a skill), the
version or commit, how to reproduce it, and what an attacker gains. We acknowledge a report within
five working days and tell you what we will do about it. We credit reporters who want credit once a
fix is released.

## Supported versions

Conjecture is pre-1.0. Security fixes are made on `main` and released in the next version; earlier
versions are not patched.

## What the design assumes

These are deliberate, and a report that one of them can be broken is in scope:

- **The console is local-only.** It refuses a request whose `Host` is not loopback, and a write
  whose `Origin` is not. Binding it to a network interface (`--allow-network`) is for a container
  whose port is published on `127.0.0.1` only.
- **Its first user is `admin` with the password `admin`** until someone changes it
  (`conjecture user password admin`). Change it before anyone else can reach the port.
- **Agents propose; a person decides.** No operation offered to agents (the CLI's `agent`
  commands or the MCP server) accepts a proposal, records a verdict or writes a project's files. An
  accepted change is applied only as the preview the person saw.
- **Conjecture writes only where it was allowed to.** A project's files are written only in a
  writable workspace, after a preview and an authorization, and never committed.
- **Conjecture runs no command it did not declare.** A check's test, scan or review runs only as
  the accepted project file binds it.

Out of scope: findings that need an attacker who can already edit the project's files or the
Conjecture installation's database, and the security of the systems Conjecture assesses.
