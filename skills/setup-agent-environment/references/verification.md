# Verify and hand off

1. Validate the workflow's syntax and supported job keys. Format and validate
   changed IaC with repository tools; inspect a plan for scope and unrelated
   changes. Run the smallest relevant build, test and private dependency restore.
2. Verify the identity, effective roles, scopes and federation claims without
   printing tokens. Allow bounded retries for documented role propagation.
   Verify non-admin Kubernetes credentials and namespace permissions.
3. Check expected reads and approved writes. Check denied operations using
   authorization reviews or other non-destructive checks; distinguish a
   forbidden response from unauthenticated, unreachable or missing resources.
   Never attempt destructive production operations to prove denial. Inspect
   transitive privileges, including secrets, pod exec and workload identities.
4. Validate an ordinary workflow separately from a real Actions-backed Copilot
   session after the setup workflow reaches the default branch. In the actual
   session verify tools, private restore, scoped cloud/cluster access, post-setup
   authentication and refresh/lifetime behavior. A successful setup-step login
   alone is not evidence that the agent retains credentials.
5. Rerun the setup to check for duplicate identities, grants, or unnecessary
   secret rotations. Verify teardown/revocation for preview grants and
   self-hosted credentials. Never test cleanup by deleting unrelated resources.

If default-branch activation, permissions, a suitable runner, a cloud account or
a real agent session is unavailable, report **configured, not runtime-verified**
and name the missing check. A failed setup step can leave an agent running with
only part of the requested environment; do not treat that as a pass.

Document the workflow location, required Actions mode, runtime tools, identity
and permission scopes, Agents settings, validation, owner, and revocation in
the existing developer documentation. Do not record secret values or tokens.
