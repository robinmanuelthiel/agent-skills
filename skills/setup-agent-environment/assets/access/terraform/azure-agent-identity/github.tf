# OPTIONAL: set the agent's identifiers as GitHub Agents secrets directly from Terraform.
# Delete this file if the user chose the script or manual setup instead.
#
# The integrations/github provider (checked up to v6.13.0) has no Agents secrets
# resource, so this calls `gh secret set --app agents`. If a newer provider version
# offers an Agents secrets resource, use that instead. Requires an authenticated `gh`
# with admin rights on the repository on the machine that runs Terraform.
variable "set_github_agents_secrets" {
  type        = bool
  default     = true
  description = "Write AZURE_CLIENT_ID, AZURE_TENANT_ID and AZURE_SUBSCRIPTION_ID as Agents secrets."
}

variable "azure_tenant_id" {
  type        = string
  description = "Tenant of the agent identity."
}

variable "azure_subscription_id" {
  type        = string
  description = "Subscription the agent signs in to."
}

locals {
  # Identifiers only (not sensitive); stored as secrets because gh and the API path
  # used here support Agents secrets.
  agents_secrets = var.set_github_agents_secrets ? {
    AZURE_CLIENT_ID       = azurerm_user_assigned_identity.agent.client_id
    AZURE_TENANT_ID       = var.azure_tenant_id
    AZURE_SUBSCRIPTION_ID = var.azure_subscription_id
  } : {}
}

resource "terraform_data" "github_agents_secret" {
  for_each = local.agents_secrets

  input = {
    repository = var.github_repository
    name       = each.key
  }
  triggers_replace = [var.github_repository, each.key, each.value]

  provisioner "local-exec" {
    command = "printf %s \"$VALUE\" | gh secret set --app agents -R \"$REPO\" \"$NAME\""
    environment = {
      VALUE = each.value
      REPO  = var.github_repository
      NAME  = each.key
    }
  }

  provisioner "local-exec" {
    when    = destroy
    command = "gh secret delete --app agents -R \"$REPO\" \"$NAME\""
    environment = {
      REPO = self.input.repository
      NAME = self.input.name
    }
  }
}
