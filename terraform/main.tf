terraform {
  required_version = ">= 1.5"
  required_providers {
    docker = { source = "kreuzwerker/docker", version = "~> 3.0" }
    local  = { source = "hashicorp/local", version = "~> 2.5" }
  }
}

provider "docker" {}

resource "docker_image" "server" {
  name = "${var.name}-server:latest"
  build {
    context = path.module
  }
  triggers = { dockerfile = filesha1("${path.module}/Dockerfile") }
}

# Docker-in-Docker necesita volúmenes propios (evita overlay sobre overlay)
resource "docker_volume" "data" {
  for_each = toset(["docker", "containerd"])
  name     = "${var.name}-${each.key}"
}

resource "docker_container" "server" {
  name       = var.name
  image      = docker_image.server.image_id
  privileged = true # solo para laboratorio
  restart    = "unless-stopped"

  dynamic "volumes" {
    for_each = docker_volume.data
    content {
      volume_name    = volumes.value.name
      container_path = "/var/lib/${volumes.key}"
    }
  }

  dynamic "ports" {
    for_each = var.ports
    content {
      internal = tonumber(ports.key)
      external = ports.value
      ip       = "127.0.0.1"
    }
  }

  upload {
    file    = "/root/.ssh/authorized_keys"
    content = file(pathexpand(var.ssh_public_key))
  }
}

resource "local_file" "inventory" {
  filename = "${path.module}/../ansible/inventory.ini"
  content  = <<-EOT
    [airline]
    ${var.name} ansible_host=127.0.0.1 ansible_port=${var.ports["22"]} ansible_user=root ansible_ssh_private_key_file=${trimsuffix(var.ssh_public_key, ".pub")}
  EOT
}

output "urls" {
  value = {
    app        = "http://localhost:${var.ports["80"]}"
    grafana    = "http://localhost:${var.ports["3000"]}"
    prometheus = "http://localhost:${var.ports["9090"]}"
  }
}
