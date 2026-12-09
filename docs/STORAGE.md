# Storage: what governs, and what happened

Conjecture is an engineering assurance platform for an organization: one installation, many
projects. It is Git-native, with a transactional operational layer. It is not a database
application that imports YAML.

Three boundaries, kept apart:

| Boundary | Is a unit of |
|---|---|
| A repository | engineering governance: its knowledge is reviewed, versioned and reverted with its code |
| A project | assurance: what is assured, against which knowledge, with what result |
| An installation | operational persistence: one database for every project it serves |

```mermaid
flowchart TB
    org["Conjecture installation<br/>one organization · shared identity · many projects"]
    clients["Console · CLI · Agents and CI/CD"]
    svc["Application services<br/>authorization · project registry · storage (SQLAlchemy, Alembic)"]
    db[("Operational records<br/>one SQLite or PostgreSQL database<br/>projects · actors · proposals and decisions · change sets<br/>campaigns and test runs · verdicts · operations")]
    git["Governed knowledge, in each project's Git repository<br/>conjecture.yaml · constitution · failure modes · checks · journeys"]
    org --- clients --> svc
    svc --> db
    svc --> git
```

Git governs. The database records what happened. The platform connects the two.

## Systems of record

| Data | System of record |
|---|---|
| Constitution, principles, laws and invariants | YAML in Git |
| Failure modes and applicability | YAML in Git |
| Check and journey definitions | YAML in Git |
| Project configuration (`conjecture.yaml`) | YAML in Git |
| The project registry: which projects, where their repositories are | Operational database |
| Actors and their permissions | Operational database |
| Proposals, decisions and change sets | Operational database |
| Campaigns and their executions | Operational database |
| Recorded test runs and their results | Operational database |
| Verdict ledger and operation log | Operational database |
| Large evidence (JUnit, SARIF, transcripts, logs) | Files in the installation's artifact store, referenced by path and digest |

Git is authoritative for governed knowledge; the database is authoritative for operational records.
A database copy of the Git knowledge (for querying) is derived: rebuilt from the files, never edited.

## One installation, one database

- **One operational database per installation**, holding every project. A project is separated
  logically: a persistent `project_id` on every project-scoped record, and authorization on it.
  No per-project databases, no federation, no multi-tenancy.
- **SQLite by default; PostgreSQL as the alternative**, implementing the same logical model and the
  same topology through the same models and migrations (SQLAlchemy and Alembic, required
  dependencies; the PostgreSQL driver is optional). Both engines are tested; portability is not
  assumed.
- **It lives outside every governed repository**, in the installation's application data directory:

  ```
  <application data>/            ~/.local/share/conjecture on Linux; the OS's application data elsewhere
    conjecture.db                the operational database (SQLite)
    artifacts/                   evidence files the records reference
    backups/
  ```

  `CONJECTURE_HOME` overrides the directory and `CONJECTURE_DATABASE_URL` the database. In Docker the
  directory is a persistent volume.
- **The CLI and the console resolve the same installation**, whatever their working directory. A
  command never creates a database because of where it was run.
- **Remote agents and pipelines go through the API**, never by opening the SQLite file. SQLite is
  never shared across machines or over a network file system.

| Deployment | Engine |
|---|---|
| One developer; a local console with several projects; a small team on one server | SQLite |
| A high-concurrency organization; a distributed or highly available deployment | PostgreSQL |

Adding a project or a user is not a reason to change engine.

## Installation

Conjecture is installed beside the systems it assures, never inside them. Adopting it changes
nothing in a team's application, database, Compose files or deployment: it reads their repositories
and their evidence, and owns its own deployment configuration.

| | Native | Docker |
|---|---|---|
| Distribution | Python package | Container image |
| Database | SQLite, embedded | SQLite, embedded |
| Persistence | The application data directory | The same directory, as a persistent volume |
| Projects registered by | CLI or console | CLI or console |
| External database | None | None |

Docker is an optional way to run it, not a dependency. A persistent volume is the container's
application data directory, so operational history survives a replaced container. The default
installation is self-contained: one installation, one embedded SQLite database, many registered
projects. None of these is required: a database server or a container for SQLite, Kubernetes,
separate storage services, an API server for local CLI use, per-project databases, or a change to
the client's own infrastructure.

**What changes from today.** Conjecture's `deploy/docker-compose.yml` is now one service with a
volume (`CONJECTURE_HOME=/data`), PostgreSQL an option (done). Bot0 runs the
console as a service in Bot0's own Compose file with `CONJECTURE_DATABASE_URL` on Bot0's database
server: that is Bot0's choice for working on Conjecture beside it, and moves to Conjecture's own
configuration. The verdicts, operations and registry rows recorded in those PostgreSQL databases are
part of the migration.

## Integrity

- **SQLite runs in WAL mode**, with foreign keys enforced, short transactions and a busy timeout.
- **Identifiers are allocated by the database**, never by counting files.
- **Decisions use optimistic concurrency.** A decision names the state it was taken on; a decision
  on a proposal that changed since is refused, not merged.
- **History is append-only.** A decision or verdict is never overwritten. Reopening, superseding and
  correcting add a record that names the one it changes, and the current state is computed from
  the history.

## Provenance

Every decision, campaign execution, recorded run and verdict records the immutable Git revision it
was taken at (the commit, and whether the tree was dirty) and the digest of each knowledge file it
rested on: the project file, the constitution, the registries. A later change to the governing
knowledge therefore never changes what a historical record meant; a record taken against knowledge
that has since changed can say so.

## Actors: authentication, authorization and attribution

| Question | Answered by |
|---|---|
| Who are you? (authentication) | A credential: a session in a console, the operating-system user for a local CLI, a token for an agent or pipeline |
| What may you do? (authorization) | The actor's role on the project |
| Who did this? (attribution) | The actor recorded on each record |

An **actor** is a person, a coding agent or an automated mechanism (a pipeline, a scheduled check),
with a stable identifier. A proposal names the agent that filed it, its decision the person who took
it, and a check that later verifies the change the mechanism. Agents never hold the authority to
decide.

**Attribution is in the schema from the first migration**, before authentication exists: every
record carries an actor id. Until sign-in arrives the recognized actors are the local operator, the
CLI's operating-system user, named agents and automated checks, so history never needs a second
migration to say who did what.

| Deployment | Authentication |
|---|---|
| CLI on your own machine | The local execution identity, no sign-in |
| Console on your own machine | Light: a local account |
| Shared or hosted console | Required on every page and API, with roles |

**Console sign-in (built).** The console asks for a user name and password on every page and API
call. Users and sessions live in the installation's database (`console_users`,
`console_sessions`), so every console on the installation shares them. Passwords are scrypt
hashes; a session keeps only the SHA-256 of its token, in an `HttpOnly`, `SameSite=Strict` cookie
that lasts seven days. Each user is a person actor (`person:<name>`), so a decision made in the
console is attributed to whoever signed in.

The first sign-in to an installation that has no users creates **`admin` / `admin`**. This is a
deliberate choice for a console that is held to its own machine (the local-only guards still
apply): it keeps first use friction-free. Change it with `conjecture user password admin`, which
also signs that user's other sessions out; the same command adds users. A shared or hosted console
must change it before anyone else can reach it.

## Portability

A project's operational history exports to a documented, versioned format that needs neither a
console nor a database to read: a directory of JSON Lines files, one per record type, with a
manifest naming the format version, the project, the export time and a digest per file. The same
format imports, so a project moves between installations and between SQLite and PostgreSQL.
Evidence files travel beside it, by the paths and digests the records name.

Built for proposals, change sets, their history and the actors they name
(`conjecture-project-export/1`, `conjecture store export <dir>` and `conjecture store import <dir>`).
Import checks every digest and record count before writing, writes in one transaction, keeps every
id and can be run again; an id that belongs to another project in the target is refused. The
repository may be at another path in the target installation. Every operational record type is in
the format: actors, change sets, proposals and their history, verdicts, operations, recorded test
runs with their JUnit, and campaigns with their executions.

## Migration from files

The records written before the database (proposals and change sets under each repository's
`.conjecture/proposals/`, verdicts and operations under `.conjecture/`, the console's project list,
campaigns and test runs under its state directory) are imported in one transaction that keeps every
identifier, relationship, timestamp and attribution. It can be run again without duplicating
anything, it reports counts by record type checked against the files, and the files are left in
place until a person removes them.

Built for every record type: proposals and change sets, verdicts and operations, recorded test
runs, the console's project list, and campaigns with their executions. Each is imported on first
use, and `conjecture store migrate` runs every import on demand and reports, per record type, what
it found, imported and could not read, beside what the database now holds.

## Slices

1. **The database** (built, except the deployment change). Installation resolution (application data directory, shared by CLI and
   console), SQLite default with WAL and the integrity settings, the project registry, actors and
   attribution, proposals, decisions and change sets with provenance and optimistic concurrency,
   project export and import, migration of the existing files. Tested on SQLite and PostgreSQL,
   including concurrent decisions. Conjecture's deployment: one service and a volume.
2. **The rest of the operational records**: verdicts and operations (built: always in the
   installation's database, attributed, a verdict with its revision, files imported once, carried
   by export and import); recorded test runs and the artifact store (built: a run in the database,
   its JUnit content-addressed under `<home>/artifacts/`, run files imported once, both carried by
   export and import with the JUnit's digest in the manifest); the console's project list (built: a
   registered project's row names its conjecture.yaml, `projects.json` imported once, a rename
   changes the row and the list together); campaigns and their executions (built: kept under
   the project, whichever folder their files were in, imported once, carried by export and
   import). Slice 2 is built.
3. **Authentication and authorization**: console sign-in and sessions (built), tokens for agents
   and pipelines, roles for shared consoles.
