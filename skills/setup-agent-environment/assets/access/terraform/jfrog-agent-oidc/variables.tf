variable "provider_name" {
  type        = string
  description = "Name of the OIDC integration in JFrog; the workflow passes it as oidc-provider-name."
}

variable "github_repository" {
  type        = string
  description = "GitHub repository (OWNER/NAME) whose agent sessions may get a token."
}

variable "subject" {
  type        = string
  default     = null
  description = "Verified `sub` claim of agent sessions (see references/platforms/github-copilot.md). Null matches the repository claim only."
}

variable "audience" {
  type        = string
  default     = null
  description = "Expected audience, if the workflow requests a custom one."
}

variable "read_group" {
  type        = string
  description = "Existing JFrog group with read-only permission on exactly the repositories the agent restores from (no deploy, delete or admin)."
}

variable "token_lifetime_seconds" {
  type        = number
  default     = 3600
  description = "Lifetime of the exchanged token. The JFrog default (60 s) expires before the agent starts; cover the expected session length, no longer."

  validation {
    condition     = var.token_lifetime_seconds >= 300 && var.token_lifetime_seconds <= 28800
    error_message = "Use between 5 minutes and 8 hours."
  }
}
