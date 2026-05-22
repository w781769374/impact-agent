# Claude Code Test Impact Agent Design

## 1. Purpose

Build a Claude Code based test impact analysis agent for software test engineers. The first version focuses on Go and Python backend repositories. It analyzes code changes, estimates affected areas, identifies risk, and produces a practical test impact report that helps testers decide what to test, where to focus, and what can receive lower testing effort.

The first version does not generate full test cases. It provides high-quality inputs for test strategy and test point design.

## 2. Target Users

Primary users are software test engineers working during requirement testing, code review, pre-release regression planning, or release risk assessment.

The tool should answer:

- What changed?
- Which modules, interfaces, tasks, tables, configs, or shared code may be affected?
- Which areas are high risk?
- What is the suggested test scope?
- What are the core test points?
- What needs confirmation from developers or product owners?
- Which areas can receive lower testing investment?

## 3. Product Workflow

The MVP runs locally inside a Git repository and is used through Claude Code.

Example natural-language request:

```text
Analyze the test impact of the current branch compared with master.
Requirement background: orders now support coupon deduction, and some old users should not see the coupon entry.
```

The agent should:

1. Detect the current Git repository.
2. Compare a base ref with the current branch or a target ref.
3. Read changed files and diffs.
4. Classify changed files.
5. Collect relevant Go and Python code context.
6. Search for related callers, routes, configs, SQL, and tests.
7. Generate impact signals and risk scoring.
8. Produce a Markdown test impact assessment report.

The first version should support optional manual context, such as requirement background, release scope, known risk, or user concerns.

## 4. MVP Scope

The MVP supports:

- Local Git repository analysis.
- `base_ref` versus current branch or specified `target_ref`.
- Go backend code.
- Python backend code.
- Optional manual requirement context.
- Markdown report output.
- Structured JSON output reserved for future CI usage.

The MVP identifies these impact categories:

- API and route changes.
- Business logic changes.
- Database, SQL, model, migration, and schema changes.
- Config, environment variable, and feature flag changes.
- Auth, permission, tenant, and security changes.
- Async job, message queue, callback, webhook, and scheduled task changes.
- Shared utility, SDK, client, and common library changes.
- Test coverage signals.

## 5. Out of Scope For MVP

The MVP does not:

- Generate complete executable test cases.
- Block CI pipelines.
- Depend on GitLab APIs.
- Provide a Web platform.
- Integrate requirement, defect, or test management systems.
- Implement complete cross-language static analysis.
- Claim full business-chain discovery when evidence is insufficient.

Uncertain conclusions must be placed in the confirmation section instead of being stated as facts.

## 6. Feasibility Review

The direction is technically feasible if the MVP is treated as an evidence-first impact assistant, not as a perfect static analysis platform.

Feasibility by capability:

- Local Git diff collection: high feasibility. Git can reliably provide changed files, hunks, commit ranges, and branch comparison.
- File classification: high feasibility. Extensions, paths, and naming conventions are enough for the first version.
- Go and Python structure detection: medium to high feasibility. Python can use the standard `ast` module. Go can start with lightweight pattern extraction for packages, functions, methods, structs, interfaces, and common router patterns.
- API, DB, config, auth, async, shared-code signals: medium feasibility. These can be detected well enough through path conventions, keywords, imports, function names, diff hunks, and surrounding code.
- Full business impact inference: medium feasibility. The model can infer likely business impact, but every important conclusion must cite code evidence or be marked as a confirmation question.
- Complete cross-service or full call-chain discovery: low feasibility for MVP. This should be deferred unless the repository has consistent architecture and dependency metadata.
- GitLab MR and CI integration: high feasibility after MVP, because it can reuse the same `ChangeSet` and reporter interfaces.

The main implementation risk is over-promising precision. The product should be positioned as a test impact co-pilot that narrows scope, highlights risks, and asks good confirmation questions. It should not claim to replace tester judgment.

## 7. Technical Control Points

The MVP should follow these control points:

- Use local Git as the only required integration.
- Use Python standard library and Git CLI first; avoid heavy parser dependencies until the core workflow proves useful.
- Use Python `ast` for Python code structure.
- Use lightweight Go parsing first, with a future path to Tree-sitter or `go list`/`go test` based enrichment.
- Cap context collection to avoid loading very large repositories into the model.
- Preserve evidence for every finding, including file path, symbol, route, config key, SQL file, or diff hunk.
- Add a confidence level to findings when useful: high, medium, or low.
- Separate deterministic signals from model-generated conclusions in JSON output.
- Treat unsupported or ambiguous frameworks as unknown and ask confirmation questions.
- Prefer useful partial results over pretending the analysis is complete.

Recommended first implementation boundary:

- CLI collects diffs, classifies files, extracts deterministic signals, computes initial risk, and emits JSON plus a Markdown draft.
- Claude Code reads the JSON, inspects selected code files when needed, and produces the final human-facing report.
- Standalone Markdown output should remain available, but the best user experience is through Claude Code.

This boundary is important because deterministic code collection and model reasoning have different strengths. Keeping them separate makes the tool easier to test, debug, and later integrate with GitLab CI.

## 8. Recommended Architecture

The tool should use a core analysis engine with pluggable inputs and reporters.

```text
Claude Code Test Impact Agent
|
+-- Input
|   +-- LocalGitInput
|   +-- ManualContextInput
|
+-- Code Intelligence
|   +-- FileClassifier
|   +-- GoAnalyzer
|   +-- PythonAnalyzer
|   +-- ContextCollector
|
+-- Impact Engine
|   +-- APIImpactRule
|   +-- DBImpactRule
|   +-- ConfigImpactRule
|   +-- AuthPermissionImpactRule
|   +-- AsyncJobImpactRule
|   +-- SharedUtilityImpactRule
|   +-- CompatibilityImpactRule
|   +-- TestCoverageSignalRule
|
+-- Risk Scoring
|   +-- RiskScorer
|
+-- Report
|   +-- MarkdownReporter
|   +-- JSONReporter
|
+-- Future Extension
    +-- GitLabMRInput
    +-- GitLabCIInput
    +-- GitLabCommentReporter
    +-- FrontendAnalyzer
    +-- RequirementSystemInput
```

The first version should combine deterministic extraction with model-assisted reasoning:

- Deterministic extraction: Git diff, changed files, file classification, basic route/function/config/SQL/test detection, caller search, and related test search.
- Model-assisted reasoning: change intent summary, business impact inference, risk explanation, test scope generation, test point generation, and confirmation question extraction.

## 9. Core Data Models

All inputs should normalize into `ChangeSet`.

```text
ChangeSet
- repo_path
- base_ref
- target_ref
- commits
- changed_files
- file_diffs
- manual_context
```

All findings should normalize into `ImpactFinding`.

```text
ImpactFinding
- category
- title
- evidence
- confidence
- affected_targets
- risk_level
- risk_reasons
- test_scope
- test_points
- questions
```

Allowed finding categories:

```text
api
business
db
config
auth
async_job
shared
compatibility
test
unknown
```

## 10. Suggested Repository Structure

Use Python for the first implementation because it is fast to build CLI tooling, Git integration, text analysis, Markdown and JSON outputs, and future GitLab API integration.

```text
impact-agent/
+-- README.md
+-- pyproject.toml
+-- src/
|   +-- impact_agent/
|       +-- cli.py
|       +-- models.py
|       +-- inputs/
|       |   +-- local_git.py
|       |   +-- manual_context.py
|       +-- classifiers/
|       |   +-- file_classifier.py
|       +-- analyzers/
|       |   +-- go_analyzer.py
|       |   +-- python_analyzer.py
|       |   +-- context_collector.py
|       +-- rules/
|       |   +-- api.py
|       |   +-- db.py
|       |   +-- config.py
|       |   +-- auth.py
|       |   +-- async_job.py
|       |   +-- shared.py
|       |   +-- tests.py
|       +-- scoring/
|       |   +-- risk_scorer.py
|       +-- prompts/
|       |   +-- report_prompt.md
|       +-- reporters/
|           +-- markdown.py
|           +-- json.py
+-- docs/
|   +-- sample-report.md
|   +-- gitlab-extension.md
+-- tests/
    +-- fixtures/
    |   +-- go_service/
    |   +-- python_service/
    +-- test_*.py
```

## 11. Impact Signals

The analysis should extract these signals when evidence exists.

### API Impact

- New, modified, or deleted routes.
- Request parameter changes.
- Response field changes.
- Status code or error code changes.
- Handler or controller logic changes.

### Business Logic Impact

- Service, use case, or core logic changes.
- Branch condition changes.
- State transition changes.
- Calculation rule changes.
- Idempotency logic changes.

### Data Impact

- SQL changes.
- Migration changes.
- ORM, model, or schema field changes.
- Query condition changes.
- Transaction logic changes.
- Cache read or write changes.

### Config Impact

- Config file changes.
- Environment variable changes.
- Feature flag changes.
- Timeout, retry, rate limit, or switch changes.

### Auth And Security Impact

- Auth middleware changes.
- Permission decision changes.
- Token, session, or cookie handling changes.
- Role, tenant, or data isolation changes.

### Async Job Impact

- Scheduled task changes.
- Message producer or consumer changes.
- Retry or compensation logic changes.
- Webhook or callback changes.

### Shared Capability Impact

- Shared utility changes.
- SDK or client changes.
- Error handling, logging, or metrics changes.
- Code used by multiple modules.

### Test Coverage Signal

- Related tests added or changed.
- Related tests missing.
- High-risk code changed without test updates.
- Existing nearby tests discovered.

## 12. Risk Scoring

Use an explainable score in the MVP.

Base weights:

- API change: +2
- Business logic change: +2
- DB, SQL, or migration change: +3
- Config or environment variable change: +2
- Auth or permission change: +3
- Async task or message change: +3
- Shared utility or SDK change: +2
- Deleted code or changed default behavior: +2

Additional weights:

- Affects multiple modules: +2
- Has multiple callers: +2
- No related test changes: +2
- Manual context contains core business keywords: +1 to +3
- Large diff size: +1 to +2

Risk reduction:

- Only test files changed: -2
- Targeted tests added or updated: -1 to -2
- Impact limited to one internal function: -1

Risk levels:

- 0 to 2: low
- 3 to 5: medium
- 6 or more: high

The model may adjust the final risk level, but the report must explain why. For example, a medium rule score can be raised to high if the change affects payment callback idempotency.

## 13. Test Scope Generation

The test scope should be derived from impact signals.

API impact should produce scope around:

- Changed interfaces.
- Main request parameter combinations.
- Response compatibility.
- Error codes and invalid inputs.
- Historical callers or client compatibility.

DB impact should produce scope around:

- New or changed field reads and writes.
- Historical data compatibility.
- Migration execution and rollback risk.
- Query result, sorting, pagination, and filtering.
- Transaction consistency.

Auth impact should produce scope around:

- Different roles.
- No-permission states.
- Expired login state.
- Cross-tenant and cross-user access.
- Historical token or session compatibility.

Async impact should produce scope around:

- Normal consumption.
- Duplicate messages or duplicate callbacks.
- Failed retries.
- Compensation tasks.
- Ordering and idempotency.

Shared utility impact should produce scope around:

- Main calling modules.
- Input boundaries.
- Error return behavior.
- Compatibility with previous behavior.

## 14. Report Format

The default report is Markdown.

```markdown
# Test Impact Assessment Report

## 1. Summary
- Overall risk level
- Suggested testing investment
- Main affected domains

## 2. Code Change Overview
- Changed file count
- Go and Python changes
- Config, SQL, script, and test changes
- Key change summary

## 3. Impact Scope
- Affected APIs
- Affected business modules
- Affected tables or fields
- Affected config items or environment variables
- Affected async or scheduled tasks
- Affected shared utilities or libraries

## 4. Risk Analysis
- Risk point
- Risk reason
- Possible issue
- Risk level
- Evidence

## 5. Suggested Test Scope
- Must-test scope
- Suggested regression scope
- Lower-investment verification scope

## 6. Core Test Points
- Functional correctness
- Boundary conditions
- Compatibility
- Idempotency
- Permission and auth
- Exception and degradation
- Data consistency

## 7. Confirmation Questions
- Questions for developers or product owners
```

Report quality rules:

- High-risk conclusions should include evidence whenever possible.
- Test scope should be specific to interfaces, modules, tasks, tables, configs, or shared functions.
- Test points should guide test design without expanding into full test-case steps.
- Uncertain points should be listed as confirmation questions.
- Low-risk areas should be named to help testers save effort.

## 15. Claude Code Integration

The first version should support light integration through a local CLI.

```bash
impact-agent analyze --base master --target HEAD --context "orders support coupon deduction"
```

The CLI should output:

- A Markdown report or report draft.
- Structured JSON containing `ChangeSet`, impact signals, findings, and risk scoring.

Claude Code can then:

1. Run the CLI to collect deterministic signals.
2. Read important changed files and relevant context.
3. Use `report_prompt.md` to generate or refine the report.
4. Clearly separate evidence-backed findings from uncertain questions.

A future `docs/claude-code-agent.md` should define the expected agent workflow.

## 16. Future GitLab Extension

The MVP should not depend on GitLab. Future GitLab support should be added through adapters:

```text
inputs/gitlab_mr.py
reporters/gitlab_comment.py
docs/gitlab-ci.md
```

Future workflow:

```text
GitLab MR ID or MR URL
-> GitLabMRInput fetches MR diff, commits, and changed files
-> Existing Impact Engine analyzes changes
-> MarkdownReporter generates report
-> GitLabCommentReporter posts or updates MR comment
```

Possible GitLab CI usage:

```yaml
impact_analysis:
  stage: test
  script:
    - impact-agent analyze --base "$CI_MERGE_REQUEST_TARGET_BRANCH_NAME" --target "$CI_COMMIT_SHA" --output impact-report.md
  artifacts:
    paths:
      - impact-report.md
```

Comment posting can be added later:

```yaml
    - impact-agent gitlab-comment --mr "$CI_MERGE_REQUEST_IID" --file impact-report.md
```

## 17. MVP Acceptance Criteria

The first version is successful when it can:

- Reliably read Git diff and changed files.
- Distinguish Go, Python, config, SQL, script, and test files.
- Identify at least six impact signal categories.
- Produce high-risk findings with evidence.
- Generate test scope that names specific interfaces, modules, configs, tables, tasks, or shared functions.
- Generate core test points suitable for test strategy design.
- Identify confirmation questions instead of guessing.
- Help a tester reduce manual impact analysis time by about 30% to 50% on real backend branches.

## 18. Implementation Decisions

These decisions are fixed for the first implementation plan:

- Use Python standard library first, plus Git CLI through subprocess calls.
- Use Python `ast` for Python source analysis.
- Use lightweight pattern-based Go extraction first.
- Use CLI options: `impact-agent analyze --base <ref> --target <ref> --context <text> --output <markdown-file> --json-output <json-file>`.
- Default `target_ref` to `HEAD` when omitted.
- Generate deterministic JSON as the primary machine-readable output.
- Generate Markdown draft from CLI for standalone usage.
- Let Claude Code refine the final report when used interactively.
- Limit context collection to changed files, nearby symbols, directly referenced routes/configs/tests, and a capped set of caller matches.
- Use small Go and Python fixture repositories that cover API, DB, config, auth, async job, shared utility, and test changes.

## 19. Implementation Risk Mitigation

Key risks and controls:

- Hallucinated impact: require evidence or mark the item as a confirmation question.
- Large repository context overload: cap file reads, caller matches, and diff hunk expansion.
- Framework diversity: support common patterns first and classify unknown patterns conservatively.
- False high-risk scoring: expose scoring reasons and allow Claude Code to explain any model adjustment.
- Missing business context: encourage optional manual context and explicitly list assumptions.
- Low trust from testers: make reports concrete, cite files and symbols, and name low-risk areas where testing can be reduced.
- Hard-to-test logic: keep deterministic extraction functions small and cover them with fixture-based tests.
