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

variable "federated_subjects" {
  type        = list(string)
  description = "Verified OIDC subjects allowed to use the identity, e.g. repo:OWNER/REPO:<verified-claim>. No default on purpose."

  validation {
    condition     = length(var.federated_subjects) > 0 && alltrue([for s in var.federated_subjects : !can(regex("\\*", s))])
    error_message = "Provide at least one explicit subject; wildcards are not allowed."
  }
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
    For AKS add e.g. "Azure Kubernetes Service Cluster User Role" on the cluster, plus an
    Azure RBAC Reader role scoped to the namespace if the cluster uses Azure RBAC.
    Avoid Owner, Contributor, User Access Administrator and subscription-wide scopes.
  EOT
}
