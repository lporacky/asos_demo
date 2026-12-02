terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 4.0"
    }
  }
}

provider "docker" {}

variable "message" {
  type    = string
  default = "Hello from Terraform"
}

resource "docker_image" "app" {
  name         = "ghcr.io/lporacky/asos_demo:cce33cbc96e46a32959bce2f380a4ee1bb0126d6"
  keep_locally = true
}

resource "docker_container" "app" {
  name  = "asos-demo"
  image = docker_image.app.image_id

  env = ["MESSAGE=${var.message}"]

  ports {
    internal = 8080
    external = 8081
    ip       = "127.0.0.1"
  }
}

output "url" {
  value = "http://localhost:8081"
}