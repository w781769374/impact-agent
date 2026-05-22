# Claude Code Report Refinement Prompt

Use the deterministic JSON from `impact-agent analyze` as evidence.

Rules:

- Keep high-risk findings evidence-backed.
- Cite file paths, symbols, routes, config keys, SQL files, or diff evidence.
- Convert low-confidence or unknown signals into confirmation questions.
- Produce test scope and test points, not complete executable test cases.
- Name lower-investment areas when evidence supports them.
- Do not claim full business-chain discovery when the JSON does not support it.
