# Verify

1. **Files and plans.** Validate changed instructions and IaC (format, validate,
   inspect the plan for scope and unrelated changes).
2. **Settings.** Check the platform settings the setup changed: secret names exist
   (never read values), network allowlist entries, and the MCP configuration saved in
   the settings matches the agreed servers and tool allowlists (the platform validates
   syntax on save; check content, no literal credentials, no unintended `*`).
3. **Identity.** Verify effective roles and scopes without printing tokens. Allow
   bounded retries for role propagation. Verify federated trust (cloud and registry)
   matches the claims observed in a real agent session, not a plain workflow run.
4. **Boundaries.** Check expected reads and approved writes. Check denied operations
   with non-destructive authorization checks (for example `kubectl auth can-i`);
   distinguish forbidden from unauthenticated, unreachable or missing. Never attempt
   destructive production operations to prove denial.
5. **Real agent session.** Start a new session in the mode the platform module
   requires (for GitHub: **Actions**, after the setup workflow is on the default
   branch; settings apply to new sessions only) and have the agent: work through the parity table
   (each tool present at the expected version), sign in with the federated identity,
   restore dependencies including private feeds, run the documented build, test and
   lint, list its MCP tools and call one read-only tool per server
   (write tools must be absent), and run the boundary checks from step 4. Review
   blocked-host warnings and refine the allowlist.
6. **Repeatability and revocation.** Rerun the setup: no duplicate identities, grants
   or secret changes. Confirm revocation works: role assignments, federated
   credentials, registry trust (for example JFrog identity mappings), secrets and MCP
   entries.

If an agent session, permissions, a host or a cloud account is unavailable, report
**configured, not runtime-verified** and name the missing check.
