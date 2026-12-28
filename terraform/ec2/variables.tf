variable "admin_cidr" {
  description = "Your public IP followed by /32. Only this address gets SSH, Grafana and Prometheus."
  type        = string

  validation {
    condition     = can(cidrhost(var.admin_cidr, 0)) && var.admin_cidr != "0.0.0.0/0"
    error_message = "Use your own address, for example 203.0.113.7/32. Find it with: curl https://checkip.amazonaws.com"
  }
}

variable "public_key_path" {
  description = "SSH public key that Ansible will use to log in."
  type        = string
  default     = "~/.ssh/todo_key.pub"
}

variable "region" {
  description = "AWS region. ap-south-1 (Mumbai) is the closest to Pakistan that needs no opt-in."
  type        = string
  default     = "ap-south-1"
}

variable "instance_type" {
  description = "Size of each server. Check it is Free Tier eligible for your account."
  type        = string
  default     = "t3.micro"
}

variable "create_monitoring_server" {
  description = "Give Prometheus and Grafana their own server (Module 7). Set to false to run one server only."
  type        = bool
  default     = true
}

variable "github_repository" {
  description = "Lets this repository's pipeline deploy. Format: OWNER@OWNER_ID/REPOSITORY@REPOSITORY_ID. The README shows how to find the numbers. Empty: no access."
  type        = string
  default     = ""
}

variable "project" {
  description = "Name used on every resource."
  type        = string
  default     = "todo"
}
