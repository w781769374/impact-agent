# Project Intelligence Layer Design

## 1. Purpose

Add a Project Intelligence Layer to Impact Agent so the tool becomes more accurate as it is used on the same repository. The goal is to help the agent understand project-specific architecture, business terminology, module ownership, call chains, test conventions, historical risk areas, and confirmed business rules while reducing repeated token usage.

This layer should turn Impact Agent from a one-time diff analyzer into a repository-aware test impact assistant.

## 2. Product Goal

The long-term behavior should be:

- The first analysis builds a useful project context baseline.
- Later analyses reuse cached project knowledge instead of rereading all documentation and code.
- Each analysis updates code facts that can be verified from the repository.
- Business assumptions are not stored as facts until confirmed by the user.
- Reports become more specific over time because the tool knows more about the repository.
- Claude Code receives compact, relevant context instead of a large raw source dump.

The guiding phrase is:

```text
The more it is used, the better it understands this project, the more precise its impact analysis becomes, and the less token context it wastes.
```

## 3. Relationship To The MVP

The existing MVP remains the foundation:

```text
Git diff
-> changed files
-> file classification
-> Go/Python lightweight analysis
-> impact signals
-> risk score
-> JSON and Markdown report
```

The Project Intelligence Layer extends this flow:

```text
Project docs and existing agent instructions
-> ProjectContextPack
-> local knowledge store
-> lightweight knowledge graph
-> relevant context retrieval
-> diff impact analysis
-> report
-> optional knowledge updates
```

This is not a replacement for Claude Code. It prepares compact, evidence-backed context for Claude Code so final reasoning is more focused and cheaper.

## 4. Project Instruction Files

The tool should discover and read project guidance files, including:

- `AGENTS.md`
- `AGENT.md`
- `CLAUDE.md`
- `.claude/CLAUDE.md`
- `README.md`
- `docs/**/*.md`
- architecture documents
- testing documents
- OpenAPI or API docs

These files may describe:

- Project architecture.
- Module responsibilities.
- Business terminology.
- Important workflows.
- Test strategy and test environment rules.
- Release or branch rules.
- Sensitive domains such as payment, permissions, tenant isolation, data consistency, or asynchronous tasks.
- Existing Claude Code instructions that should influence analysis behavior.

The tool should not send all of these files to the model on every run. It should summarize and index them into reusable project context.

## 5. ProjectContextPack

Introduce a reusable context artifact:

```text
ProjectContextPack
- project_name
- architecture_summary
- domain_terms
- module_map
- testing_rules
- release_rules
- risk_domains
- important_docs
- doc_source_hashes
- generated_at
```

The context pack is regenerated only when source documents change. It should be compact enough to pass to Claude Code regularly.

Recommended generated files:

```text
.impact-agent/generated/project-summary.md
.impact-agent/generated/module-map.md
.impact-agent/generated/risk-knowledge.md
```

These generated files should be treated as local analysis artifacts by default. A team may later decide whether to commit curated versions.

## 6. Local Knowledge Store

Add a local repository knowledge store under:

```text
.impact-agent/
  project.db
  index_state.json
  generated/
```

Use SQLite first because it is available in the Python standard library, easy to inspect, and sufficient for the initial graph.

The store should preserve:

- Project documents and their hashes.
- Module summaries.
- Business terms and aliases.
- File classifications.
- Code symbols.
- API routes.
- Database tables and fields.
- Config keys and environment variables.
- Queue topics, jobs, callbacks, and webhooks.
- External services or SDK clients.
- Test files and likely coverage relationships.
- Historical analysis summaries.
- User-confirmed business rules.

## 7. Lightweight Knowledge Graph

Do not introduce a graph database in the first implementation. Model the graph in SQLite.

Node types:

```text
module
file
symbol
api
db_table
db_field
config_key
queue_topic
job
external_service
test_file
business_capability
business_rule
```

Edge types:

```text
defines
calls
routes_to
reads_table
writes_table
uses_config
publishes
consumes
covered_by
belongs_to_domain
depends_on
confirmed_by_user
```

Every node or edge should keep evidence:

```text
evidence_file
evidence_line
source
confidence
first_seen_commit
last_seen_commit
last_verified_at
```

This makes reports traceable and prevents the agent from presenting guesses as facts.

## 8. Memory Classes

The tool must separate memory into three classes.

### Code Facts

Facts directly extracted from code, config, SQL, or API files.

Examples:

- `POST /orders` is registered in `internal/order/router.go`.
- `CreateOrder` calls `OrderService`.
- `orders` table has a `coupon_id` field.

These can be updated automatically.

### Document Facts

Facts extracted from project documentation or agent instruction files.

Examples:

- `AGENTS.md` says payment changes require regression testing.
- `docs/testing.md` says old clients must be included in compatibility checks.

These can be referenced automatically but should cite the source document.

### Business Inferences

Inferences produced by the model or by repeated analysis.

Examples:

- Old users probably cannot use coupons.
- Coupon write-off may happen after payment success.

These must not become stored business facts until the user confirms them.

## 9. Incremental Update Flow

Each analysis should update the project knowledge incrementally:

```text
1. Read git diff.
2. Identify changed files.
3. Re-parse only changed files and directly related files.
4. Update code facts for changed files.
5. Mark stale nodes and edges when evidence disappears.
6. Retrieve nearby graph context for changed symbols.
7. Generate impact signals using diff plus knowledge graph.
8. Produce report and suggested knowledge updates.
```

This prevents large repositories from being fully re-indexed on every analysis.

## 10. Relevant Context Retrieval

Before asking Claude Code to reason deeply, the CLI should produce compact context:

```text
RelevantContext
- changed files
- changed symbols
- related APIs
- related modules
- related DB tables
- related configs
- related async jobs
- related tests
- known business rules
- known testing rules
- historical risk notes
- uncertain or stale knowledge
```

Retrieval should prefer:

- Directly changed code.
- One-hop relations from changed symbols.
- High-risk known domains.
- User-confirmed business rules.
- Project testing rules.
- Recently changed stale edges.

This is the main token reduction mechanism.

## 11. Learning Loop

Every report should include a section for possible knowledge updates:

```text
Suggested Knowledge Updates
- [auto/code-fact] POST /orders/preview added in router.go.
- [auto/code-fact] orders.discount_amount added in migration file.
- [needs-confirmation] Old users cannot use coupons server-side.
- [needs-confirmation] Coupon write-off happens after payment success.
```

Only code facts and document facts can be stored automatically.

Business inferences require explicit user confirmation through a later command such as:

```bash
impact-agent learn --from-report impact-report.json
impact-agent confirm-rule "Old users cannot use coupons server-side"
```

The initial implementation can avoid interactive confirmation and simply write suggested updates into the report.

## 12. Claude Code Integration

Claude Code should remain the final reasoning layer.

Recommended workflow:

```text
impact-agent analyze
-> deterministic JSON
-> ProjectContextPack
-> relevant graph subcontext
-> compact report draft
-> Claude Code reads only the compact context plus selected source files
-> Claude Code produces final test impact report
```

New CLI commands to add over time:

```bash
impact-agent init
impact-agent index
impact-agent analyze --base master --context "coupon deduction"
impact-agent explain --target "POST /orders"
impact-agent learn --from-report impact-report.json
impact-agent confirm-rule "business rule text"
```

`impact-agent explain` is especially useful for testers because it can answer:

- What does this API affect?
- Which service or repository does this handler call?
- Which tables/configs/tasks are related?
- Which test files are likely relevant?
- What project-specific rules should I remember while testing this area?

## 13. Token Reduction Strategy

The layer reduces token usage through:

- Cached summaries of project instruction files.
- Source hash checks to avoid re-summarizing unchanged docs.
- SQLite-backed code facts and graph edges.
- Retrieval of only changed and nearby graph context.
- Separate compact JSON for Claude Code.
- Avoiding repeated full-source or full-doc reads.

Token savings should never come at the cost of hiding uncertainty. When the store is stale or incomplete, the report should say so.

## 14. Phased Roadmap

### Phase 1: Project Context Pack

Add document discovery for `AGENTS.md`, `AGENT.md`, `CLAUDE.md`, `.claude/CLAUDE.md`, `README.md`, and selected docs.

Outputs:

- `ProjectContextPack`
- doc hashes
- compact project summary
- testing and risk rules

### Phase 2: Local Knowledge Store

Add `.impact-agent/project.db` and store:

- files
- symbols
- routes
- configs
- database tables
- test relationships
- project docs

### Phase 3: Relevant Context Retrieval

Use changed files and symbols to retrieve a compact related context pack for analysis.

### Phase 4: Lightweight Knowledge Graph

Add graph-style nodes and edges in SQLite with evidence and confidence.

### Phase 5: Learning Loop

Add suggested knowledge updates and user-confirmed business rules.

### Phase 6: GitLab And CI Reuse

Allow GitLab CI and MR analysis to reuse the same context pack and knowledge store.

## 15. Implementation Controls

- Do not store model guesses as facts without user confirmation.
- Every stored fact should have source and confidence.
- Every report should distinguish known facts, likely impact, and questions.
- Generated local knowledge should default to `.impact-agent/` and should be ignored by Git unless the team opts in.
- The tool should still work when no project instruction files exist.
- The tool should still produce useful output before the knowledge store is mature.
- Stale facts must be detected through source hashes or missing evidence.

## 16. Acceptance Criteria

This layer is valuable when:

- Repeated analyses on the same repository require fewer raw files to be read.
- Reports cite project-specific testing rules from instruction files.
- Reports mention known business domains and module ownership.
- Changed APIs can retrieve nearby service, DB, config, async, and test context.
- Suggested knowledge updates are useful and do not silently become unverified facts.
- Test engineers feel the tool understands the project better after repeated use.
