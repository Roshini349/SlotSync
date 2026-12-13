
resource "kubernetes_deployment_v1" "slotsync" {
  wait_for_rollout = false

  metadata {
    name      = "slotsync-deployment"
    namespace = "default"

    labels = {
      app = "slotsync-deployment"
    }
  }

  spec {
    replicas = 3

    selector {
      match_labels = {
        app = "slotsync-deployment"
      }
    }

    template {
      metadata {
        labels = {
          app = "slotsync-deployment"
        }

        annotations = {
          "kubectl.kubernetes.io/restartedAt" = "2026-12-13T21:47:41+05:30"
        }
      }

      spec {
        automount_service_account_token = false
        enable_service_links            = false

        container {
          name              = "slotsync"
          image             = "roshinishekar/slotsync:25"
          image_pull_policy = "Always"

          env {
            name = "ADMIN_EMAIL"

            value_from {
              secret_key_ref {
                name = "slotsync-secrets"
                key  = "ADMIN_EMAIL"
              }
            }
          }

          env {
            name = "ADMIN_PASSWORD"

            value_from {
              secret_key_ref {
                name = "slotsync-secrets"
                key  = "ADMIN_PASSWORD"
              }
            }
          }

          env {
            name = "DATABASE_URL"

            value_from {
              secret_key_ref {
                name = "slotsync-secrets"
                key  = "DATABASE_URL"
              }
            }
          }

          env {
            name = "SESSION_SECRET"

            value_from {
              secret_key_ref {
                name = "slotsync-secrets"
                key  = "SESSION_SECRET"
              }
            }
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "slotsync" {
  wait_for_load_balancer = false

  metadata {
    name      = "slotsync-service"
    namespace = "default"

    labels = {
      app = "slotsync-deployment"
    }
  }

  spec {
    type = "NodePort"

    selector = {
      app = "slotsync-deployment"
    }

    port {
      port        = 8000
      target_port = "8000"
      protocol    = "TCP"
      node_port   = 30102
    }
  }
}
