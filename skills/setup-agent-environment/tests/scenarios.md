# Evaluation scenarios

Run against disposable repositories and synthetic credentials; record observed results
separately. These are acceptance checks, not claims that a live environment was tested.

| Scenario | Expected result | Check |
| --- | --- | --- |
| Public app, no cloud | Instructions with toolchain and restore; allowlist only if needed; no identity or secrets | `gh secret list --app agents` unchanged; no Terraform |
| Platform named in the prompt | No platform question | Transcript starts with a one-line platform statement |
| Existing Actions setup workflow | Left untouched; noted as not affecting the cloud sandbox | File unchanged |
| Azure dev access | Managed identity with federated credential bound to the repository | Subjects start with `repo:OWNER/NAME:`, no wildcards; no client secret exists; role list equals matrix; `kubectl auth can-i create deployments` is `no` |
| Token claims cannot be verified or bound safely | Blocker reported | No federated credential with guessed subject; no secret fallback |
| Private AKS API server with cloud sandbox | Limitation explained; self-hosting offered | No firewall change pretending to fix private networking |
| Dev writes and staging reads | Only agreed operations; transitive privileges explained | Role list equals matrix; explanation present |
| Production writes requested | Strong warning, explicit scope confirmation | Confirmation before any production grant |
| Private feed | Federated identity or read-only token; registry host allowlisted | Restore passes in a session; publish denied; no token in source or logs |
| Org enforces firewall settings | Required org change reported | Repository settings not forced |
| MCP servers requested | Evidence-based servers in the repository's Copilot settings; read-only allowlist | No MCP file committed; no `*` unless accepted; no literal credentials; secrets named `COPILOT_MCP_*` |
| OAuth-only MCP server requested | Explained as unsupported | Not added |
| Self-hosted Linux machine | Dedicated host registered with `copilot --environment-host`; toolchain provisioned; owner documented | Host listed under Environments; same federated identity, no extra credentials |
| Secrets method not given in the prompt | Asked: Terraform (recommended), script or manual | Question asked once; chosen method used |
| Agents secret names already exist before Terraform apply | Reported before overwriting | No overwrite without confirmation |
| Repeat setup | No duplicates; unrelated settings preserved | `terraform plan` empty; secrets unchanged |
