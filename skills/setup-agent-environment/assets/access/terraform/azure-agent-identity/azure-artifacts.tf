# OPTIONAL: read access to Azure Artifacts feeds for the agent identity.
# Delete this file if the repository uses no Azure Artifacts feed.
#
# Feed access is an Azure DevOps permission, not Azure RBAC: the identity is added to
# the Azure DevOps organization and granted a role on each feed. Configure the
# azuredevops provider (org_service_url + authentication) with the provisioning
# principal, never with the agent identity.
variable "azure_artifacts_feeds" {
  type = map(object({
    feed_id    = string
    project_id = optional(string) # null for organization-scoped feeds
    role       = optional(string, "reader")
  }))
  default     = {}
  description = <<-EOT
    Feeds the agent restores from. Roles: "reader" (only packages already in the
    feed) or "collaborator" (Feed and Upstream Reader: also pulls new versions from
    upstream sources). Never "contributor" or "administrator" by default.
  EOT

  validation {
    condition     = alltrue([for f in values(var.azure_artifacts_feeds) : contains(["reader", "collaborator"], f.role)])
    error_message = "Agent feed roles are limited to reader or collaborator."
  }
}

variable "azure_devops_license_type" {
  type        = string
  default     = "express"
  description = "Access level for the identity in the organization (express = Basic). Verify the level your organization needs for feed access."
}

resource "azuredevops_service_principal_entitlement" "agent" {
  count                = length(var.azure_artifacts_feeds) > 0 ? 1 : 0
  origin               = "aad"
  origin_id            = azurerm_user_assigned_identity.agent.principal_id
  account_license_type = var.azure_devops_license_type
}

resource "azuredevops_feed_permission" "agent" {
  for_each = var.azure_artifacts_feeds

  feed_id             = each.value.feed_id
  project_id          = each.value.project_id
  role                = each.value.role
  identity_descriptor = azuredevops_service_principal_entitlement.agent[0].descriptor
}
