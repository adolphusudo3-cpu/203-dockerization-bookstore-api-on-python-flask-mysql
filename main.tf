terraform {
  required_version = ">= 1.3.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "key_name" {
  type    = string
  default = "udo1"
}

variable "github_repo_url" {
  type    = string
  default = "https://REDACTED_GITHUB_TOKEN@github.com/adolphusudo3-cpu/203-dockerization-bookstore-api-on-python-flask-mysql.git"
}

data "aws_ami" "amzn2" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["amzn2-ami-hvm-*-x86_64-gp2"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

resource "aws_security_group" "bookstore_sg" {
  name        = "bookstore-api-sg"
  description = "Allow SSH and HTTP for Bookstore API"

  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "bookstore-api-sg"
  }
}

resource "aws_instance" "bookstore_web" {
  ami                    = data.aws_ami.amzn2.id
  instance_type          = "t3.small"
  key_name               = var.key_name
  vpc_security_group_ids = [aws_security_group.bookstore_sg.id]

  user_data = <<-EOF
              #!/bin/bash
              set -euxo pipefail
              yum update -y
              amazon-linux-extras install docker -y
              systemctl enable --now docker
              usermod -aG docker ec2-user

              curl -SL "https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64" -o /usr/local/bin/docker-compose
              chmod +x /usr/local/bin/docker-compose

              yum install -y git
              rm -rf /opt/bookstore
              git clone "${var.github_repo_url}" /opt/bookstore
              cd /opt/bookstore

              docker-compose up -d --build
              EOF

  tags = {
    Name = "Web Server of Bookstore"
  }
}

output "bookstore_api_url" {
  value       = "http://${aws_instance.bookstore_web.public_dns}"
  description = "Bookstore Web API URL"
}

output "bookstore_public_ip" {
  value       = aws_instance.bookstore_web.public_ip
  description = "EC2 Public IP"
}

output "ssh_command" {
  value       = "ssh -i ~/.ssh/${var.key_name}.pem ec2-user@${aws_instance.bookstore_web.public_dns}"
  description = "SSH connection command"
}
