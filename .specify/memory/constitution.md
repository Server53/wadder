<!--
SYNC IMPACT REPORT (temporary, remove before commit)
Version change: 0.0.0 (placeholder scaffold, never populated) → 1.0.0 (initial adoption)
Bump rationale: MAJOR — this is the first ratified version; the placeholder template is
  replaced wholesale, which is the only backwards-incompatible governance change possible here.
Modified principles: none — all five sections were unresolved placeholder tokens
  ([PRINCIPLE_1_NAME] … [PRINCIPLE_5_NAME]) → I. Offline-Mode UUID Correctness
  II. Non-Negotiable Security Posture III. Fail-Closed and Recoverable Mutations
  IV. Minimal Fixed Technology Stack (NON-NEGOTIABLE) V. Verifiable Simplicity
Added sections: "Technology Stack Constraints" (template SECTION_2 placeholder),
  "Development Workflow" (template SECTION_3 placeholder), populated "Governance"
Removed sections: none
Deferred items: none. Ratified date 2026-12-28 is inferred from the date this file was
  first written (repo has no earlier populated constitution); correct it if adoption is
  dated differently.
-->

# WAdder Constitution

## Core Principles

### I. Offline-Mode UUID Correctness

The application's reason for existing is a correct UUID in `whitelist.json` for players who
join an offline-mode (non-premium / "pirate") Minecraft account. A player whose online-mode
UUID differs from the offline UUID cannot log in, so any change to identity resolution MUST NOT
introduce a regression here.

- UUID MUST be derived exactly as Mojang derives it for offline servers: MD5 over the literal
  string `OfflinePlayer:<Username>`, then the three version/variant nibbles applied to produce
  the protocol's offline UUID in its v3 shape — the same value Java's `UUID.nameUUIDFromBytes`
  returns. This algorithm is fixed by protocol, not a design choice, and MUST NOT be swapped
  for another hashing scheme "for modernness".
- Username comparison MUST be case-insensitive and MUST ignore whitespace and colour codes,
  because Mojang resolves nicknames case-insensitively and an entry stored in another case is
  invisible to a case-sensitive lookup.
- A player MUST have at most one entry. Re-adding an existing player MUST update that entry in
  place, never append a duplicate name with a different UUID.
- The derived UUID is the whole contract. Never accept a client-supplied UUID or bypass the
  derivation; the derivation is verified, not trusted input.
- Verification is empirical: after any change, adding a known offline account MUST yield a UUID
  that the server accepts, checked against the running server, not against a unit test only.

### II. Non-Negotiable Security Posture

The application holds a server-administration credential (RCON) and writes to the server's
whitelist. Every code path MUST assume hostile input and hostile network position.

- Secrets MUST come from environment only, never from source, image layers, or client-side code.
  No secret value, no derived value, and no RCON password may appear in logs, error text, HTTP
  responses, or API responses.
- The client-facing password MUST NOT be a bare stored comparison: compare a constant-time hash of
  a client-supplied digest against a server-side hash, so the comparison cost does not leak the
  secret and the secret itself is never stored in clear text.
- Every state-changing endpoint MUST be authenticated AND rate-limited per client, and MUST
  return a distinct, non-revealing response for unknown users, bad credentials, and duplicate
  entries.
- All Minecraft-derived strings written into `whitelist.json` and issued as RCON commands MUST be
  validated against a strict allowlist pattern before use. Command construction MUST NOT rely on
  string concatenation of user input.
- The whitelist file MUST be written atomically (temp file plus rename) with restrictive file
  permissions, and the service MUST run with the minimum privileges needed. Deployment MUST NOT
  expose the API on plain HTTP beyond a trusted boundary; TLS termination is expected in front of
  the container.
- Dependencies MUST be pinned by `uv.lock`, installed from a locked, no-dev state, and MUST be
  reviewed for known advisories before an upgrade lands.

### III. Fail-Closed and Recoverable Mutations

The application is the only writer between an operator and a live server's allowlist. A failed
operation MUST leave the server in a state an operator can reason about.

- Validate everything before the first write. Any invalid or rejected input MUST be refused
  without touching `whitelist.json` or sending an RCON command.
- File writes and the `whitelist reload` MUST be separately observable. When reload fails, the
  response MUST state which half succeeded, because the file is already changed and the server is
  still running the old list.
- Errors MUST be reported to the caller in a form the operator can act on, without leaking
  internals: no tracebacks, no absolute paths, no credentials, no raw driver exceptions.
- The result of `whitelist reload` MUST be checked, never discarded.
- No endpoint may perform a destructive action (removing entries, truncating files, clearing the
  whitelist) unless that behaviour is specified and agreed in advance.
- Idempotency is required for repeated submissions: the same username added twice MUST end with
  the same `whitelist.json` content as adding it once.

### IV. Minimal Fixed Technology Stack (NON-NEGOTIABLE)

The stack is already chosen and MUST NOT be changed without explicit user approval and a
demonstrated necessity.

- Fixed stack, do not add to it without asking: Python 3.13, FastAPI, uvicorn, `mcrcon`, `uv` for
  environment and dependency management, `pydantic` for request models, static HTML plus vanilla
  JavaScript served by FastAPI, Docker via `Dockerfile` and `docker-compose.yml`.
- Adding a dependency, replacing a dependency, or introducing a framework, ORM, database, or
  build-time toolchain REQUIRES prior user agreement. Record the agreement in the feature spec
  before implementation starts.
- Only modern, safe, maintained solutions are allowed: no deprecated APIs, no unmaintained
  packages, no vendored forks, no "temporary" insecure shortcuts.
- Configuration MUST stay environment-variable driven with a single prefix (`WADDER_`); no
  configuration file format may replace it without approval.

### V. Verifiable Simplicity

A small, readable application is the reliable application. YAGNI applies to every addition.

- Each module MUST have one responsibility: HTTP surface in `api.py`, whitelist file semantics in
  `whitelist.py`, configuration loading in `environment.py`, shared helpers in `utils.py`.
- Public behaviour MUST be covered by automated tests that run without a live Minecraft server,
  plus a documented manual check against the real server before release. Offline UUID derivation
  and the RCON failure path MUST be tested specifically.
- Every non-obvious deviation from the obvious implementation MUST carry a one-line comment
  stating the constraint that forces it.
- No speculative abstraction, no configuration knob, and no compatibility layer without a current
  caller.

## Technology Stack Constraints

- Runtime: Python 3.13 on `uv`, dependencies locked in `uv.lock`, installed with `uv sync
  --frozen --no-dev`.
- Framework: FastAPI served by uvicorn; request and response models defined with `pydantic`.
- Server control: RCON over `mcrcon` using the credentials supplied by environment variables.
- Frontend: static `static/index.html` with vanilla JavaScript, no bundler and no framework; no
  client-side build step is introduced.
- Packaging: Docker image built from the locked dependency set, orchestrated by `docker-compose.yml`,
  environment loaded from an env file that is never committed.
- Persistence: the server's own `whitelist.json`, edited in place; the application adds no database
  of its own and MUST NOT invent a second source of truth for the whitelist.

## Development Workflow

- Governance flow follows Spec Kit: each change gets a feature spec before implementation, and the
  resulting plan and tasks reference this constitution's principles by number.
- Any change to authentication, secret handling, UUID derivation, whitelist file writing, or RCON
  interaction MUST be reviewed against principles I, II, and III before it is merged.
- Any dependency change MUST be accompanied by the approval required by principle IV.
- A change is complete only when: automated tests covering the change pass, the manual live-server
  check named in principle I passes, and no secret appears in the diff or the runtime output.
- Deployment changes MUST keep `docker-compose.yml` consistent with `Dockerfile` and with the
  environment variable contract documented in `README.md`.

## Governance

This constitution supersedes all other development practices and guidance for WAdder. Where a
spec, plan, task list, or README conflicts with it, this document wins and the conflict is
resolved before implementation continues.

- Amendments: propose the change, state the principle affected and the reason, update this file in
  the same change as the code it governs, and record the version bump.
- Versioning follows semantic versioning: MAJOR for a removed or redefined principle, MINOR for an
  added or materially expanded principle or section, PATCH for clarifications and wording only.
- Every feature plan and task list MUST state explicitly which principles it satisfies and any
  principle it intentionally deviates from, with justification.
- Compliance review: each change is checked against principles I, II, III, and IV before merge, and
  against V during review of complexity and scope.
- Unresolved placeholders MUST be listed as TODO items and reported rather than silently filled
  with plausible values.

**Version**: 1.0.1 | **Ratified**: 2026-12-28 | **Last Amended**: 2026-12-31