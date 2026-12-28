# evals

Checks that the agent answers correctly and safely.

- `domains/`: questions, expected answers and paraphrases for each domain
- `routing/`: checks that the agent picks the right domain
- `isolation/`: checks that account A never sees account B's data
- `runner/`: code that runs the evals
