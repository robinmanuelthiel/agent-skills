output "client_id" {
  value       = azurerm_user_assigned_identity.agent.client_id
  description = "Store as the Agents variable AZURE_AGENT_CLIENT_ID (not sensitive)."
}

output "principal_id" {
  value       = azurerm_user_assigned_identity.agent.principal_id
  description = "Object ID, for audits and preview-namespace grants made by trusted automation."
}
