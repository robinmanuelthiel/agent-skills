# Verify and hand off

1. Validate changed files: instructions, MCP JSON (before it is saved in the settings), IaC (format,
   validate, inspect a plan for scope and unrelated changes).
2. Verify the identity, effective roles and scopes without printing secrets or tokens.
   Allow bounded retries for documented role propagation. Verify non-admin Kubernetes
   credentials and namespace permissions.
3. Check expected reads and approved writes. Check denied operations with
   authorization reviews or other non-destructive checks (for example
   `kubectl auth can-i`); distinguish forbidden from unauthenticated, unreachable or
   missing. Never attempt destructive production operations to prove denial.
4. Start a **real agent session** in the chosen environment (a new one, so settings
   apply) and have it: install the toolchain from the instructions, restore
   dependencies, run the smallest build and test, sign in with the agreed method, call
   each configured MCP tool, and run the access checks from step 3. Review blocked-host
   warnings and refine the allowlist.
5. Rerun the setup to check for duplicate identities, grants or unnecessary secret
   rotations. Verify revocation: removing role assignments, deleting the secret, and
   for self-hosted hosts, deregistering and deleting the host.

If an agent session, permissions, a host or a cloud account is unavailable, report
**configured, not runtime-verified** and name the missing check.

Document in the existing developer documentation (template:
`assets/readme-snippet.md`): environment, tools, identity and permission scopes,
secret names (never values), allowlist additions, MCP servers, owner, rotation and
revocation.
