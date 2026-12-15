resource "kubernetes_config_map_v1" "characterforge" {
  metadata {
    name      = "characterforge-config"
    namespace = var.namespace

    labels = {
      "app.kubernetes.io/managed-by" = "OpenTofu"
    }
  }

  data = {
    APP_HOST      = "0.0.0.0"
    APP_PORT      = "8080"
    DB_HOST       = "postgres"
    DB_PORT       = "5432"
    POSTGRES_DB   = "characterforge"
    POSTGRES_USER = "characterforge"
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "kubernetes_service_v1" "characterforge" {
  metadata {
    name      = "characterforge"
    namespace = var.namespace

    labels = {
      "app.kubernetes.io/managed-by" = "OpenTofu"
    }
  }

  spec {
    selector = {
      app = "characterforge"
    }

    port {
      name        = "http"
      port        = 80
      target_port = "http"
      protocol    = "TCP"
    }

    type = "ClusterIP"
  }

  lifecycle {
    prevent_destroy = true
  }
}