# Security groups are firewalls. Anything not listed here is blocked.

locals {
  # Ports the monitoring server reads metrics from on the app server.
  metrics_ports = {
    backend       = 5000
    node_exporter = 9100
    cadvisor      = 8081
  }
  # Web pages on the monitoring server that only you can open.
  dashboard_ports = {
    grafana    = 3000
    prometheus = 9090
  }
}

resource "aws_security_group" "app" {
  name        = "${var.project}-app"
  description = "Web server: HTTP for everyone, SSH for the admin"
  vpc_id      = aws_vpc.main.id
  tags        = { Name = "${var.project}-app" }
}

resource "aws_vpc_security_group_ingress_rule" "app_http" {
  security_group_id = aws_security_group.app.id
  description       = "Website"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}

resource "aws_vpc_security_group_ingress_rule" "app_ssh" {
  security_group_id = aws_security_group.app.id
  description       = "SSH for Ansible"
  cidr_ipv4         = var.admin_cidr
  ip_protocol       = "tcp"
  from_port         = 22
  to_port           = 22
}

resource "aws_vpc_security_group_egress_rule" "app_out" {
  security_group_id = aws_security_group.app.id
  description       = "Updates and image downloads"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

resource "aws_security_group" "monitoring" {
  count       = var.create_monitoring_server ? 1 : 0
  name        = "${var.project}-monitoring"
  description = "Prometheus and Grafana: admin only"
  vpc_id      = aws_vpc.main.id
  tags        = { Name = "${var.project}-monitoring" }
}

# The metrics ports accept the monitoring server only, never the internet.
resource "aws_vpc_security_group_ingress_rule" "app_metrics" {
  for_each                     = var.create_monitoring_server ? local.metrics_ports : {}
  security_group_id            = aws_security_group.app.id
  description                  = "Prometheus reads ${each.key}"
  referenced_security_group_id = aws_security_group.monitoring[0].id
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
}

resource "aws_vpc_security_group_ingress_rule" "monitoring_admin" {
  for_each          = var.create_monitoring_server ? merge(local.dashboard_ports, { ssh = 22 }) : {}
  security_group_id = aws_security_group.monitoring[0].id
  description       = "Admin access to ${each.key}"
  cidr_ipv4         = var.admin_cidr
  ip_protocol       = "tcp"
  from_port         = each.value
  to_port           = each.value
}

resource "aws_vpc_security_group_egress_rule" "monitoring_out" {
  count             = var.create_monitoring_server ? 1 : 0
  security_group_id = aws_security_group.monitoring[0].id
  description       = "Updates, image downloads and reading metrics"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}
