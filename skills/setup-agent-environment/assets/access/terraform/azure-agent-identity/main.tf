# Dedicated, passwordless Azure identity for a cloud coding agent.
# Apply with a SEPARATE provisioning principal, never with the agent's identity.
terraform {
  required_version = ">= 1.5"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

resource "azurerm_user_assigned_identity" "agent" {
  name                = var.identity_name
  resource_group_name = var.resource_group_name
  location            = var.location
}

# Trust only the verified OIDC subject(s) of the agent session. Inspect the real
# claims first (see references/platforms/github.md); do not guess and do not
# broaden to wildcards or arbitrary pull requests.
resource "azurerm_federated_identity_credential" "agent" {
  for_each = toset(var.federated_subjects)

  name                = "agent-${substr(sha1(each.value), 0, 8)}"
  resource_group_name = var.resource_group_name
  parent_id           = azurerm_user_assigned_identity.agent.id
  audience            = ["api://AzureADTokenExchange"]
  issuer              = "https://token.actions.githubusercontent.com"
  subject             = each.value
}

# One entry per row of the agreed permission matrix. Keep scopes narrow
# (resource group / resource / AKS namespace), never the whole subscription.
resource "azurerm_role_assignment" "agent" {
  for_each = var.role_assignments

  scope                = each.value.scope
  role_definition_name = each.value.role
  principal_id         = azurerm_user_assigned_identity.agent.principal_id
  description          = each.value.reason
}
