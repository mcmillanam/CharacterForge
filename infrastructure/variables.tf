variable "kubeconfig_path" {
  description = "Path to the local Kubernetes configuration file"
  type        = string
  default     = "~/.kube/config"
}

variable "kube_context" {
  description = "Kubernetes context used by OpenTofu"
  type        = string
  default     = "minikube"
}

variable "namespace" {
  description = "Existing CharacterForge Kubernetes namespace"
  type        = string
  default     = "characterforge"
}