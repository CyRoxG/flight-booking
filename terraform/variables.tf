variable "name" {
  description = "Nombre del servidor local"
  type        = string
  default     = "airline-server"
}

variable "ssh_public_key" {
  description = "Ruta a la llave pública SSH"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}

variable "ports" {
  description = "Puerto interno => puerto en tu máquina"
  type        = map(number)
  default = {
    "22"   = 2222
    "80"   = 8080
    "3000" = 3000
    "9090" = 9090
  }
}
