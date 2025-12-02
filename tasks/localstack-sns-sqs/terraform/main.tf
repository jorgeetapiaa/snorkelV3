terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  required_version = ">= 1.0.0"
}

# AWS provider configured for LocalStack
provider "aws" {
  region                      = "us-east-1"
  access_key                  = "test"
  secret_key                  = "test"
  skip_credentials_validation = true
  skip_requesting_account_id  = true
  s3_use_path_style           = true

  endpoints {
    sns = "http://localstack:4566"
    sqs = "http://localstack:4566"
    iam = "http://localstack:4566"
    sts = "http://localstack:4566"
  }
}

###############################
# SNS Topic
###############################

resource "aws_sns_topic" "topic" {
  name = "localstack-sns-topic"
}

###############################
# SQS Queues
###############################

resource "aws_sqs_queue" "dlq" {
  name = "localstack-dead-letter-queue"
}

resource "aws_sqs_queue" "queue" {
  name = "localstack-queue"

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = 3
  })
}

###############################
# Queue Policy allowing SNS to send messages
###############################

data "aws_iam_policy_document" "sqs_policy" {

  statement {
    effect = "Allow"
    actions = [
      "sqs:SendMessage",
      "sqs:GetQueueAttributes",
      "sqs:GetQueueUrl"
    ]

    principals {
      type        = "AWS"
      identifiers = ["*"]
    }

    resources = [
      aws_sqs_queue.queue.arn
    ]

    condition {
      test     = "ArnEquals"
      variable = "aws:SourceArn"
      values   = [aws_sns_topic.topic.arn]
    }
  }
}

resource "aws_sqs_queue_policy" "queue_policy" {
  queue_url = aws_sqs_queue.queue.id
  policy    = data.aws_iam_policy_document.sqs_policy.json
}

##########################
# SNS → SQS subscription  
##########################

resource "aws_sns_topic_subscription" "sns_to_sqs" {
  topic_arn = aws_sns_topic.topic.arn
  protocol  = "sqs"
  endpoint  = aws_sqs_queue.queue.arn

  # Only deliver messages that have matching attributes
  filter_policy = jsonencode({
    source = ["terraform"]
    level  = ["info"]
  })
}

###############################
# Outputs required for solution.sh
###############################

output "topic_arn" {
  value = aws_sns_topic.topic.arn
}

output "queue_url" {
  value = aws_sqs_queue.queue.id
}