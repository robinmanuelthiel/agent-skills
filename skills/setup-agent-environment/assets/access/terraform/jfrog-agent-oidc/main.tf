# JFrog Platform OIDC trust for the cloud agent: the agent's GitHub Actions OIDC token is
# exchanged for a short-lived, read-only Artifactory token. No stored JFrog credentials.
# Apply with a separate JFrog admin/provisioning token, never with the agent's identity.
# Provider configuration (`provider "platform" { url = ... }`) comes from the root module.
terraform {
  required_version = ">= 1.5"
  required_providers {
    platform = {
      source  = "jfrog/platform"
      version = "~> 2.2"
    }
  }
}

resource "platform_oidc_configuration" "github" {
  name          = var.provider_name
  description   = "GitHub Actions OIDC for the Copilot cloud agent of ${var.github_repository}"
  issuer_url    = "https://token.actions.githubusercontent.com"
  provider_type = "GitHub"
  audience      = var.audience
}

# Maps tokens from the verified agent sessions to a read-only group. Every claim in
# claims_json must match; keep repository plus the verified subject.
resource "platform_oidc_identity_mapping" "agent" {
  name          = "${var.provider_name}-agent"
  description   = "Read-only package access for the Copilot cloud agent"
  provider_name = platform_oidc_configuration.github.name
  priority      = 1

  claims_json = jsonencode(merge(
    { repository = var.github_repository },
    var.subject == null ? {} : { sub = var.subject },
  ))

  token_spec = {
    scope      = "applied-permissions/groups:\"${var.read_group}\""
    audience   = "*@*"
    expires_in = var.token_lifetime_seconds
  }
}
