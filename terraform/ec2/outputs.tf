output "website" {
  description = "Works after Ansible has finished."
  value       = "http://${aws_instance.server["app"].public_ip}"
}

output "grafana" {
  value = try("http://${aws_instance.server["monitoring"].public_ip}:3000", "no monitoring server")
}

output "prometheus" {
  value = try("http://${aws_instance.server["monitoring"].public_ip}:9090", "no monitoring server")
}

output "app_public_ip" {
  description = "Save as the GitHub variable APP_HOST."
  value       = aws_instance.server["app"].public_ip
}

output "app_security_group_id" {
  description = "Save as the GitHub variable APP_SECURITY_GROUP_ID."
  value       = aws_security_group.app.id
}
