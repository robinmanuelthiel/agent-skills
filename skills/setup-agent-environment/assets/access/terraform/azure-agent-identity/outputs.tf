output "client_id" {
  value       = azurerm_user_assigned_identity.agent.client_id
  description = "Client ID of the agent identity; store with tenant and subscription ID for the agent (not sensitive)."
}

output "principal_id" {
  value       = azurerm_user_assigned_identity.agent.principal_id
  description = "Object ID, for audits and preview-namespace grants made by trusted automation."
}
