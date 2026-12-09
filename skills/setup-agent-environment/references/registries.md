# Private package and image registries

Discover the actual package manager, lockfile, feeds, registry hosts, and CI
restore behavior. Authenticate before the first private restore. Keep tokens
and credentials scoped to the required registry host and repository; do not
send them to a public fallback registry or put them in committed configuration.

Prefer the provider's short-lived workload federation or scoped read token when
it supports **downloads**. Verify that the authentication mechanism covers
consumption: trusted publishing alone does not establish read access. When a
passwordless method is unavailable, obtain a read-only credential with expiry,
rotation and an owner; do not silently reuse a developer or deployment token.
Do not grant publishing, pushing, deletion or administration by default.

Configure the relevant package manager's supported credential provider or
temporary user-level configuration. Consider npm lifecycle scripts and other
install hooks as untrusted code with access to the runner environment; avoid
exposing cloud credentials to them unnecessarily. Do not cache credential
files, home directories containing tokens, or authenticated Docker config.
Ensure ephemeral credentials survive only as long as needed and are removed
from persistent self-hosted runners.

Test a real authenticated restore/pull, then check that publishing or push is
not authorized when read-only is requested. Distinguish auth failures from
network or package-resolution failures without printing credential values.
