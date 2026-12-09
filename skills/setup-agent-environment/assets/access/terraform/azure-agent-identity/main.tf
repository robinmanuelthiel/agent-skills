# Dedicated managed identity for the cloud coding agent, with federated credentials
# bound to the GitHub repository (no secrets). Apply with a SEPARATE provisioning
# principal, never with the agent's identity. Provider configuration (for example
# `provider "azurerm" { features {} }`) comes from the repository's root module.
#
# Optional files: github.tf (Agents secrets), azure-artifacts.tf (feed access).
terraform {
  required_version = ">= 1.5"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
    # Only needed by azure-artifacts.tf; remove together with that file.
    azuredevops = {
      source  = "microsoft/azuredevops"
      version = "~> 1.16"
    }
  }
}

check "subjects_match_repository" {
  assert {
    condition     = alltrue([for s in var.federated_subjects : startswith(s, "repo:${var.github_repository}:")])
    error_message = "Every federated subject must start with repo:<github_repository>:."
  }
}

resource "azurerm_user_assigned_identity" "agent" {
  name                = var.identity_name
  resource_group_name = var.resource_group_name
  location            = var.location
}

# Trust only the verified OIDC subject(s) of the agent's sessions for this repository.
# Inspect the real token claims in an agent session first; never use wildcards or
# trust arbitrary pull requests or forks.
resource "azurerm_federated_identity_credential" "agent" {
  for_each = toset(var.federated_subjects)

  name                = "agent-${substr(sha1(each.value), 0, 8)}"
  resource_group_name = var.resource_group_name
  parent_id           = azurerm_user_assigned_identity.agent.id
  audience            = [var.oidc_audience]
  issuer              = var.oidc_issuer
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
