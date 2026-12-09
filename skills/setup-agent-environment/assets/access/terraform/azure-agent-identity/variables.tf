variable "auth_mode" {
  type        = string
  description = "managed_identity (self-hosted VM, passwordless) or client_secret (hosted environment without federation)."

  validation {
    condition     = contains(["managed_identity", "client_secret"], var.auth_mode)
    error_message = "auth_mode must be managed_identity or client_secret."
  }
}

variable "identity_name" {
  type        = string
  description = "Name of the agent's identity or application."
}

variable "resource_group_name" {
  type        = string
  default     = null
  description = "Resource group for the managed identity (managed_identity mode only)."
}

variable "location" {
  type        = string
  default     = null
  description = "Azure region for the managed identity (managed_identity mode only)."
}

variable "secret_rotation_days" {
  type        = number
  default     = 30
  description = "client_secret mode: rotate the secret after this many days. The secret expires one day later."

  validation {
    condition     = var.secret_rotation_days >= 1 && var.secret_rotation_days <= 90
    error_message = "Use a rotation period between 1 and 90 days."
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
    For AKS add "Azure Kubernetes Service Cluster User Role" on the cluster, plus a
    namespace-scoped reader role when the cluster uses Azure RBAC.
    Avoid Owner, Contributor, User Access Administrator and subscription-wide scopes.
  EOT
}
