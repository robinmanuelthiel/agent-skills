output "client_id" {
  value       = local.client_id
  description = "Client ID of the agent identity (not sensitive)."
}

output "principal_id" {
  value       = local.principal_id
  description = "Object ID, for audits and preview-namespace grants made by trusted automation."
}

output "managed_identity_id" {
  value       = local.use_mi ? azurerm_user_assigned_identity.agent[0].id : null
  description = "managed_identity mode: resource ID to attach to the self-hosted VM."
}

output "client_secret" {
  value       = local.use_mi ? null : azuread_application_password.agent[0].value
  sensitive   = true
  description = "client_secret mode: pipe into the platform secret script; never print it."
}
