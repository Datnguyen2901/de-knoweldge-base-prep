# Image Processing Pipeline — Reference Implementation

## Architecture

## Key Patterns

### 1. SQS as buffer (not direct S3→Lambda)
- Decouples ingestion rate from processing rate
- Built-in retry (3x) + DLQ for poison pills
- Lambda can batch up to 5-10 messages per invocation

### 2. Idempotency via DynamoDB ConditionExpression
```
ConditionExpression="attribute_not_exists(object_key)"
```
On retry, the PutItem fails silently — the item is skipped. No duplicate variants or notifications.

### 3. Presigned URL for upload
- Client never sees AWS credentials
- Server controls upload path, expiration, content type
- No public bucket policy needed

### 4. TTL on DynamoDB
- 90-day auto-expiry keeps the table clean without manual cleanup

## Senior Interview Talking Points

- **Security:** "I'd add KMS encryption on S3 and DynamoDB, VPC endpoints for S3/DynamoDB so traffic never traverses the internet, and IAM condition keys restricting s3:prefix to the raw/ upload path."
- **Cost:** "Lambda memory at 1024 MB and 120s timeout costs ~$0.20/1000 invocations. S3 lifecycle rules archive originals after 30 days and delete after 90. DynamoDB pay-per-request is idle-cost-free."
- **Observability:** "CloudWatch metrics on ApproximateNumberOfMessagesVisible for ASG scaling. Structured JSON logging from Lambda. X-Ray tracing for the full S3→SQS→Lambda→DynamoDB path."
- **Failure modes:** "If Lambda throttles, messages stay in SQS and retry. If S3 is down, SQS retains messages. If DynamoDB is down, Lambda fails and SQS retries. The only data loss scenario is SQS message expiry — 14 days."
