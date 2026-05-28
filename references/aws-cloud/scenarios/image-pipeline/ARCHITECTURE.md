# Image Processing Pipeline — Reference Architecture

## High Level Flow

```
Client ──PUT (presigned URL)──▶ S3 (uploads/ raw/ )
                                    │
                                    ▼ S3 Event Notification
                              SQS Queue
                                    │ (pull)
                                    ▼
                         Lambda (image processor)
                                    │
                          ┌─────────┼─────────┐
                          ▼         ▼         ▼
                    S3 variants/  DynamoDB    SNS (on success)
                    {thumb,mid,   (metadata)  (email/SMS)
                     full}
```

## Why SQS Instead of Direct S3→Lambda

| Factor | Direct S3 → Lambda | S3 → SQS → Lambda |
|---|---|---|
| Retry | Lambda retries 3x, then drops | SQS retries up to maxReceiveCount, then DLQ |
| Backpressure | Throttles with 429 | SQS buffers, Lambda scales to match |
| Batch | 1 event per invocation | Up to 10,000 messages per batch |
| Idempotency | Must handle yourself | Same, but easier with message dedup ID |

## Presigned URL Generation

Client calls your API to get a presigned URL:

```
GET /upload-url?filename=photo.jpg&contentType=image/jpeg
  → Response: { url: "https://bucket.s3.amazonaws.com/...?AWSAccessKeyId=...&Signature=...", object_key: "raw/abc123/photo.jpg" }
```

The presigned URL is generated server-side using:

```python
import boto3

s3 = boto3.client("s3")
url = s3.generate_presigned_url(
    "put_object",
    Params={
        "Bucket": "my-bucket",
        "Key": f"raw/{user_id}/{uuid}.jpg",
        "ContentType": "image/jpeg",
    },
    ExpiresIn=3600,
)
```

## Error Handling Strategy

| Failure | Handling |
|---|---|
| Invalid image (type/size) | Lambda returns immediately, no retry. SQS moves to DLQ after 1 attempt. |
| Corrupted image | Same as above. |
| S3 resize variant upload fails | Lambda raises exception → SQS retries (up to 3) → DLQ |
| DynamoDB write fails | SQS retries → DLQ. Idempotency key prevents duplicates on retry. |
| SNS notification fails | Non-critical — logged, not retried. |
