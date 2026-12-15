output "namespace" {
  description = "CharacterForge Kubernetes namespace"
  value       = var.namespace
}

output "configmap_name" {
  description = "OpenTofu-managed application ConfigMap"
  value       = kubernetes_config_map_v1.characterforge.metadata[0].name
}

output "service_name" {
  description = "OpenTofu-managed application Service"
  value       = kubernetes_service_v1.characterforge.metadata[0].name
}

output "service_cluster_ip" {
  description = "Internal ClusterIP of the application Service"
  value       = kubernetes_service_v1.characterforge.spec[0].cluster_ip
}

output "service_port" {
  description = "CharacterForge Service port"
  value       = kubernetes_service_v1.characterforge.spec[0].port[0].port
}