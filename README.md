# Impact Agent

Impact Agent is a local test impact analysis CLI designed for Claude Code workflows.

The MVP analyzes local Git changes in Go and Python backend repositories, extracts deterministic impact signals, scores risk, and emits JSON plus a Markdown draft.

## MVP Usage

```bash
impact-agent analyze --base master --target HEAD --context "orders support coupon deduction" --output impact-report.md --json-output impact-report.json
```

## MVP Boundary

- Local Git only.
- Go and Python backend code first.
- Evidence-first findings.
- No GitLab dependency in the first version.
- No complete executable test-case generation.
