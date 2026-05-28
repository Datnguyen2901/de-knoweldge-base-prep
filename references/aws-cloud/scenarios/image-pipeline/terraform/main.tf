// Terraform: S3 + SQS + Lambda + DynamoDB + SNS

# --- S3 Bucket ---
resource "aws_s3_bucket" "images" {
  bucket = "image-pipeline-${var.environment}"
}

resource "aws_s3_bucket_public_access_block" "images" {
  bucket = aws_s3_bucket.images.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# --- SQS Queue + DLQ ---
resource "aws_sqs_queue" "dlq" {
  name = "image-pipeline-dlq"
  message_retention_seconds = 1209600  # 14 days
}

resource "aws_sqs_queue" "ingestion" {
  name = "image-pipeline-ingestion"

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = 3
  })

  visibility_timeout_seconds = 120  # matches Lambda timeout + processing window
}

# --- S3 Event Notification to SQS ---
resource "aws_s3_bucket_notification" "image_uploaded" {
  bucket = aws_s3_bucket.images.id

  queue {
    queue_arn = aws_sqs_queue.ingestion.arn
    events    = ["s3:ObjectCreated:*"]
    filter_prefix = "raw/"
  }
}

resource "aws_lambda_permission" "allow_sqs" {
  statement_id  = "AllowExecutionFromSQS"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.processor.function_name
  principal     = "sqs.amazonaws.com"
  source_arn    = aws_sqs_queue.ingestion.arn
}

# --- Lambda ---
resource "aws_lambda_function" "processor" {
  function_name = "image-processor"
  role          = aws_iam_role.lambda_role.arn
  runtime       = "python3.12"
  handler       = "handler.lambda_handler"
  filename      = "lambda/lambda.zip"
  timeout       = 120
  memory_size   = 1024

  environment {
    variables = {
      BUCKET_NAME     = aws_s3_bucket.images.id
      DYNAMODB_TABLE  = aws_dynamodb_table.metadata.name
      SNS_TOPIC_ARN   = aws_sns_topic.notification.arn
    }
  }

  reserved_concurrent_executions = 10
}

resource "aws_iam_role" "lambda_role" {
  name = "image-processor-role"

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

resource "aws_iam_policy" "lambda_policy" {
  name = "image-processor-policy"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject"
        ]
        Resource = "${aws_s3_bucket.images.arn}/*"
      },
      {
        Effect = "Allow"
        Action = [
          "dynamodb:PutItem",
          "dynamodb:GetItem"
        ]
        Resource = aws_dynamodb_table.metadata.arn
      },
      {
        Effect = "Allow"
        Action = "sns:Publish"
        Resource = aws_sns_topic.notification.arn
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes"
        ]
        Resource = aws_sqs_queue.ingestion.arn
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "attach" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = aws_iam_policy.lambda_policy.arn
}

# --- Event Source Mapping (SQS → Lambda) ---
resource "aws_lambda_event_source_mapping" "sqs_trigger" {
  event_source_arn = aws_sqs_queue.ingestion.arn
  function_name    = aws_lambda_function.processor.arn
  batch_size       = 5
}

# --- DynamoDB ---
resource "aws_dynamodb_table" "metadata" {
  name         = "image-metadata"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "object_key"

  attribute {
    name = "object_key"
    type = "S"
  }

  ttl {
    attribute_name = "ttl"
    enabled        = true
  }
}

# --- SNS ---
resource "aws_sns_topic" "notification" {
  name = "image-processing-notifications"
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.notification.arn
  protocol  = "email"
  endpoint  = var.notification_email
}
