# infra

Access rules, sandboxing and deployment.

- `policies/`: storage and database access rules
- `sandbox/`: per-session query engine image
- `deploy/`: deployment configuration. `langfuse/` runs Langfuse and is started by `compose.yml` at the root, see [Traces](../agent/README.md#traces)

Do not commit secrets here.
