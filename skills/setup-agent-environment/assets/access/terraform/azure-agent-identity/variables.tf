variable "identity_name" {
  type        = string
  description = "Name of the agent's user-assigned managed identity."
}

variable "resource_group_name" {
  type        = string
  description = "Resource group that holds the identity."
}

variable "location" {
  type        = string
  description = "Azure region."
}

variable "github_repository" {
  type        = string
  description = "GitHub repository (OWNER/NAME) whose agent sessions may use the identity."
}

variable "federated_subjects" {
  type        = list(string)
  description = "Verified OIDC subjects of the agent's tokens for var.github_repository (for example repo:OWNER/NAME:<verified-claim>). No default on purpose."

  validation {
    condition     = length(var.federated_subjects) > 0 && alltrue([for s in var.federated_subjects : !can(regex("\\*", s))])
    error_message = "Provide at least one explicit subject; wildcards are not allowed."
  }
}

variable "oidc_issuer" {
  type        = string
  default     = "https://token.actions.githubusercontent.com"
  description = "OIDC issuer of the agent's tokens; confirm it against a real session token."
}

variable "oidc_audience" {
  type        = string
  default     = "api://AzureADTokenExchange"
  description = "Audience the token is requested for."
}

variable "role_assignments" {
  type = map(object({
    scope  = string
    role   = string
    reason = string
  }))
  default     = {}
  description = <<-EOT
    Least-privilege grants from the confirmed permission matrix. Example:
    { dev_reader = { scope = "<rg id>", role = "Reader", reason = "agent debugging of dev" } }
    For AKS add "Azure Kubernetes Service Cluster User Role" on the cluster, plus a
    namespace-scoped reader role when the cluster uses Azure RBAC.
    Avoid Owner, Contributor, User Access Administrator and subscription-wide scopes.
  EOT
}
