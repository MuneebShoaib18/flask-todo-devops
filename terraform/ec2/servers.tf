# The newest official Ubuntu 24.04 image. 099720109477 is Canonical, the maker
# of Ubuntu. Naming the owner stops look-alike images from being picked.
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}

resource "aws_key_pair" "admin" {
  key_name   = "${var.project}-key"
  public_key = file(pathexpand(var.public_key_path))
}

locals {
  servers = merge(
    { app = aws_security_group.app.id },
    var.create_monitoring_server ? { monitoring = aws_security_group.monitoring[0].id } : {},
  )
}

resource "aws_instance" "server" {
  for_each = local.servers

  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.public.id
  vpc_security_group_ids = [each.value]
  key_name               = aws_key_pair.admin.key_name

  root_block_device {
    volume_type = "gp3"
    volume_size = 12
    encrypted   = true
  }

  # Only the newer, token-based metadata service. It blocks a common way of
  # stealing a server's AWS credentials.
  metadata_options {
    http_tokens = "required"
  }

  # A newer Ubuntu image must not replace a running server and its data.
  lifecycle {
    ignore_changes = [ami]
  }

  tags = { Name = "${var.project}-${each.key}" }
}

# Hands the server addresses to Ansible, so nobody copies them by hand.
resource "local_file" "inventory" {
  filename        = "${path.module}/../../ansible/inventory.ini"
  file_permission = "0600"
  content = templatefile("${path.module}/inventory.tftpl", {
    servers = {
      for name, server in aws_instance.server :
      name => { public_ip = server.public_ip, private_ip = server.private_ip }
    }
    key_path = trimsuffix(var.public_key_path, ".pub")
  })
}
