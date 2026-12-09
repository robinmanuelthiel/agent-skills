# Dedicated Azure identity for a cloud coding agent.
# Apply with a SEPARATE provisioning principal, never with the agent's identity.
#
#   auth_mode = "managed_identity"  -> user-assigned identity to attach to a self-hosted VM (no secret)
#   auth_mode = "client_secret"     -> service principal with an expiring secret, for hosted
#                                      environments without federated sign-in (needs user consent)
terraform {
  required_version = ">= 1.5"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
    azuread = { source = "hashicorp/azuread", version = "~> 3.0" }
    time    = { source = "hashicorp/time", version = "~> 0.12" }
  }
}

locals {
  use_mi       = var.auth_mode == "managed_identity"
  principal_id = local.use_mi ? azurerm_user_assigned_identity.agent[0].principal_id : azuread_service_principal.agent[0].object_id
  client_id    = local.use_mi ? azurerm_user_assigned_identity.agent[0].client_id : azuread_application.agent[0].client_id
}

# --- managed_identity ---------------------------------------------------------
resource "azurerm_user_assigned_identity" "agent" {
  count               = local.use_mi ? 1 : 0
  name                = var.identity_name
  resource_group_name = var.resource_group_name
  location            = var.location
}

# --- client_secret --------------------------------------------------------------
resource "azuread_application" "agent" {
  count        = local.use_mi ? 0 : 1
  display_name = var.identity_name
}

resource "azuread_service_principal" "agent" {
  count     = local.use_mi ? 0 : 1
  client_id = azuread_application.agent[0].client_id
}

resource "time_rotating" "agent_secret" {
  count         = local.use_mi ? 0 : 1
  rotation_days = var.secret_rotation_days
}

resource "azuread_application_password" "agent" {
  count          = local.use_mi ? 0 : 1
  application_id = azuread_application.agent[0].id
  display_name   = "agent-environment"
  end_date       = timeadd(time_rotating.agent_secret[0].rfc3339, "${var.secret_rotation_days * 24 + 24}h")
  rotate_when_changed = {
    rotation = time_rotating.agent_secret[0].id
  }
}

# --- permissions: one entry per row of the agreed permission matrix -------------
# Keep scopes narrow (resource group / resource / AKS namespace), never the subscription.
resource "azurerm_role_assignment" "agent" {
  for_each = var.role_assignments

  scope                = each.value.scope
  role_definition_name = each.value.role
  principal_id         = local.principal_id
  description          = each.value.reason
}
