# Intentionally insecure Terraform configurations for testing IaC scanning

terraform {
  required_version = ">= 1.0"
}

provider "aws" {
  region = "us-east-1"
}

# Issue 1: S3 bucket with public access
resource "aws_s3_bucket" "public_bucket" {
  bucket = "my-public-data-bucket"
}

resource "aws_s3_bucket_public_access_block" "public_bucket" {
  bucket = aws_s3_bucket.public_bucket.id

  block_public_acls       = false
  block_public_policy     = false
  ignore_public_acls      = false
  restrict_public_buckets = false
}

# Issue 2: RDS database without encryption
resource "aws_db_instance" "unencrypted_db" {
  identifier     = "production-db"
  engine         = "mysql"
  engine_version = "5.7"
  instance_class = "db.t2.micro"

  allocated_storage = 20
  storage_encrypted = false
  
  master_username = "admin"
  master_password = "SimplePassword123"
  
  skip_final_snapshot = true
}

# Issue 3: Security group with wide-open ingress
resource "aws_security_group" "wide_open" {
  name = "wide-open-sg"

  ingress {
    from_port   = 0
    to_port     = 65535
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# Issue 4: EC2 instance without monitoring
resource "aws_instance" "unmonitored" {
  ami           = "ami-0c55b159cbfafe1f0"
  instance_type = "t2.micro"

  monitoring = false

  tags = {
    Name = "unmonitored-instance"
  }
}

# Issue 5: Lambda function with overly permissive role
resource "aws_iam_role" "lambda_role" {
  name = "lambda-execution-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
    }]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "lambda-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action   = ["s3:*", "ec2:*", "iam:*"]
      Effect   = "Allow"
      Resource = "*"
    }]
  })
}

# Issue 6: CloudTrail not enabled
resource "aws_cloudtrail" "disabled_trail" {
  name                          = "disabled-trail"
  s3_bucket_name                = aws_s3_bucket.public_bucket.id
  is_multi_region_trail         = false
  include_global_service_events = false
  is_enabled                    = false
  depends_on                    = [aws_s3_bucket.public_bucket]
}

# Issue 7: VPC Flow Logs not configured
resource "aws_vpc" "no_flow_logs" {
  cidr_block = "10.0.0.0/16"

  tags = {
    Name = "vpc-without-flow-logs"
  }
}
