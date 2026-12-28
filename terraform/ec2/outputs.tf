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

output "deploy_role" {
  description = "Save as the GitHub variable AWS_DEPLOY_ROLE."
  value       = try(aws_iam_role.github_deploy[0].arn, "none: github_repository is not set")
}
