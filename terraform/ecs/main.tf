# Module 2, second option: run the same three containers on AWS ECS (Fargate),
# where AWS manages the servers. This is a separate Terraform project, so
# creating or destroying it never touches the EC2 servers.
#
# Fargate is billed while it runs. Destroy it straight after the demo:
#   terraform destroy
#
# Demo limits: one task, and the database files disappear when it stops. A real
# system would keep the data in Amazon RDS.

terraform {
  required_version = ">= 1.9"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

variable "dockerhub_user" {
  description = "Your Docker Hub username. The images must be pushed first."
  type        = string
}

variable "image_tag" {
  type    = string
  default = "latest"
}

variable "region" {
  type    = string
  default = "ap-south-1"
}

provider "aws" {
  region = var.region

  default_tags {
    tags = { Project = local.name, ManagedBy = "terraform" }
  }
}

locals {
  name         = "todo-ecs"
  secret_names = toset(["DB_PASSWORD", "SECRET_KEY"])
}

# --- Network: the default VPC that every AWS account has --------------------

data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
  filter {
    name   = "default-for-az"
    values = ["true"]
  }
}

resource "aws_security_group" "web" {
  name        = local.name
  description = "Website on port 8080"
  vpc_id      = data.aws_vpc.default.id
}

resource "aws_vpc_security_group_ingress_rule" "web" {
  security_group_id = aws_security_group.web.id
  description       = "Website"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 8080
  to_port           = 8080
}

resource "aws_vpc_security_group_egress_rule" "out" {
  security_group_id = aws_security_group.web.id
  description       = "Image downloads and logs"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

# --- Secrets: random values, kept encrypted in Parameter Store ---------------

resource "random_password" "secret" {
  for_each = local.secret_names
  length   = 32
  special  = false
}

resource "aws_ssm_parameter" "secret" {
  for_each = local.secret_names
  name     = "/${local.name}/${each.key}"
  type     = "SecureString"
  value    = random_password.secret[each.key].result
}

# --- Permissions: let ECS write logs and read those two secrets --------------

data "aws_iam_policy_document" "ecs_can_use_role" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "read_secrets" {
  statement {
    actions   = ["ssm:GetParameters"]
    resources = [for parameter in aws_ssm_parameter.secret : parameter.arn]
  }
}

resource "aws_iam_role" "execution" {
  name               = "${local.name}-execution"
  assume_role_policy = data.aws_iam_policy_document.ecs_can_use_role.json
}

resource "aws_iam_role_policy_attachment" "logs" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "secrets" {
  name   = "read-secrets"
  role   = aws_iam_role.execution.id
  policy = data.aws_iam_policy_document.read_secrets.json
}

# --- The application ---------------------------------------------------------

resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/${local.name}"
  retention_in_days = 3
}

resource "aws_ecs_cluster" "main" {
  name = local.name
}

locals {
  secret_arn = { for key, parameter in aws_ssm_parameter.secret : key => parameter.arn }

  # Containers in one task share a network, so they reach each other on
  # 127.0.0.1 instead of by name.
  containers = [
    {
      name      = "db"
      image     = "public.ecr.aws/docker/library/postgres:17-alpine"
      essential = true
      environment = [
        { name = "POSTGRES_DB", value = "todo" },
        { name = "POSTGRES_USER", value = "todo" },
      ]
      secrets = [{ name = "POSTGRES_PASSWORD", valueFrom = local.secret_arn["DB_PASSWORD"] }]
      healthCheck = {
        command  = ["CMD-SHELL", "pg_isready -U todo -d todo"]
        interval = 10
        retries  = 5
      }
    },
    {
      name      = "backend"
      image     = "${var.dockerhub_user}/todo-backend:${var.image_tag}"
      essential = true
      dependsOn = [{ containerName = "db", condition = "HEALTHY" }]
      environment = [
        { name = "DB_HOST", value = "127.0.0.1" },
        { name = "DB_NAME", value = "todo" },
        { name = "DB_USER", value = "todo" },
      ]
      secrets = [
        { name = "DB_PASSWORD", valueFrom = local.secret_arn["DB_PASSWORD"] },
        { name = "SECRET_KEY", valueFrom = local.secret_arn["SECRET_KEY"] },
      ]
    },
    {
      name         = "frontend"
      image        = "${var.dockerhub_user}/todo-frontend:${var.image_tag}"
      essential    = true
      dependsOn    = [{ containerName = "backend", condition = "START" }]
      environment  = [{ name = "BACKEND_HOST", value = "127.0.0.1" }]
      portMappings = [{ containerPort = 8080 }]
    },
  ]
}

resource "aws_ecs_task_definition" "app" {
  family                   = local.name
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 512
  memory                   = 1024
  execution_role_arn       = aws_iam_role.execution.arn

  container_definitions = jsonencode([
    for container in local.containers : merge(container, {
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = aws_cloudwatch_log_group.app.name
          awslogs-region        = var.region
          awslogs-stream-prefix = container.name
        }
      }
    })
  ])
}

resource "aws_ecs_service" "app" {
  name            = local.name
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.app.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = data.aws_subnets.default.ids
    security_groups  = [aws_security_group.web.id]
    assign_public_ip = true
  }

  depends_on = [aws_iam_role_policy.secrets, aws_iam_role_policy_attachment.logs]
}

output "how_to_open" {
  value = "AWS Console > ECS > Clusters > ${local.name} > Tasks > open the task, copy its Public IP, then visit http://PUBLIC_IP:8080"
}
