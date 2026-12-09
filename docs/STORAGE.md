# Storage: what governs, and what happened

Conjecture is a Git-native assurance system with a transactional operational layer. It is not a
database application that imports YAML.

## Systems of record

| Data | System of record |
|---|---|
| Constitution, principles, laws and invariants | YAML in Git |
| Failure modes and applicability | YAML in Git |
| Check and journey definitions | YAML in Git |
| Project configuration (`conjecture.yaml`) | YAML in Git |
| Proposals, decisions and change sets | Operational store |
| Campaigns and their executions | Operational store |
| Recorded test runs and their results | Operational store |
| Verdict ledger and operation log | Operational store |
| Actors, credentials and sessions | Operational store |
| Large evidence (JUnit, SARIF, transcripts, logs) | Files, referenced from the store by path and digest |

Git governs: what a project is held to is reviewed, versioned and reverted with its code. The store
records what happened when that knowledge was applied. A database copy of the Git knowledge (for
querying) is derived: it is rebuilt from the files and never edited.

## The operational store

- **SQLite by default**, with no server to run. **PostgreSQL** is supported through the same models
  and migrations (SQLAlchemy and Alembic), selected by `CONJECTURE_DATABASE_URL`. Both are tested;
  portability is not assumed.
- **Where it lives.** Without `CONJECTURE_DATABASE_URL`, each project's records are in
  `<project root>/.conjecture/conjecture.db`, beside the project they describe, so a CLI in the
  repository and a console that knows the project read the same records. With it, one database
  holds many projects, keyed by project.
- **Append-only history.** A decision or verdict is never overwritten. Reopening, superseding and
  correcting add a record that names the one it changes; the current state is computed from the
  history.
- **Concurrency.** Identifiers are allocated by the store, not by counting files, and a decision is
  taken in a transaction that refuses a stale state.

## Provenance

Every decision, campaign execution, recorded run and verdict records the repository revision it
was taken at (commit, and whether the tree was dirty) and the digest of each knowledge file it
rested on (the project file, the constitution, the registries). A record taken against knowledge
that has since changed can then say so.

## Portability

A project's operational history exports to a documented, versioned format that needs neither a
console nor a database to read: a directory of JSON Lines files, one per record type, with a
manifest naming the format version, the project, the export time and a digest per file. The same
format imports, so history moves between SQLite and PostgreSQL and between installations. Evidence
files travel beside it, by the paths and digests the records name.

## Actors: authentication, authorization and attribution

Three questions, kept apart:

| Question | Answered by |
|---|---|
| Who are you? (authentication) | A credential: a password and session in a console, the local account for the CLI, a token for an agent or a pipeline |
| What may you do? (authorization) | The actor's role and the deployment's rules |
| Who did this? (attribution) | The actor recorded on each record |

An **actor** is a person, a coding agent or an automated mechanism (a pipeline, a scheduled check).
A proposal names the agent that filed it, its decision names the person who took it, and a check
that later verifies the change names the mechanism. Agents never hold the authority to decide.

| Deployment | Authentication |
|---|---|
| CLI on your own machine | The local execution identity (the operating-system user), no sign-in |
| Console on your own machine | Light: a local account |
| Shared or hosted console | Required on every page and API, with roles |

**No default credential.** The first administrator is created on first run: by the person, at the
console's first-run page, or with a one-time setup code the console prints to its own terminal.

## Migration from files

The JSON and JSON Lines records written before the store (proposals and change sets under
`.conjecture/proposals/`, verdicts and operations under `.conjecture/`, campaigns and test runs under
the console's state directory) are imported in one transaction that keeps every identifier,
relationship, timestamp and attribution. It can be run again without duplicating anything, it
reports counts by record type checked against the files, and the files are left in place until a
person removes them.

## Slices

1. The store: SQLite default, the operational tables, provenance, export and import, migration of
   proposals and change sets, tested on SQLite and PostgreSQL, including concurrent decisions.
2. Verdicts and operations move onto the same default (they already have tables), then campaigns
   and recorded test runs.
3. Actors: the actor model on every record, first-run administrator, console sign-in and sessions,
   tokens for agents and pipelines, roles for shared consoles.
