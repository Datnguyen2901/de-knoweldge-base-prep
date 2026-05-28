import json
import os
import uuid
from datetime import datetime, timezone

import boto3
from PIL import Image
from io import BytesIO

BUCKET = os.environ["BUCKET_NAME"]
TABLE  = os.environ["DYNAMODB_TABLE"]
SNS_ARN = os.environ["SNS_TOPIC_ARN"]

SIZES = {
    "thumbnail": (150, 150),
    "medium":    (640, 640),
    "full":      (2048, 2048),
}

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
sns = boto3.client("sns")
table = dynamodb.Table(TABLE)


def lambda_handler(event, context):
    for record in event["Records"]:
        process_record(record)


def process_record(record):
    body = json.loads(record["body"])
    s3_event = body["Records"][0]
    bucket = s3_event["s3"]["bucket"]["name"]
    raw_key = s3_event["s3"]["object"]["key"]

    object_key = raw_key
    user_id = raw_key.split("/")[1]

    # 1. Download the original
    response = s3.get_object(Bucket=bucket, Key=raw_key)
    original_bytes = response["Body"].read()

    # 2. Validate — type and size
    content_type = response.get("ContentType", "")
    if "image" not in content_type:
        raise ValueError(f"invalid content type: {content_type}")

    max_bytes = 10 * 1024 * 1024  # 10 MB
    if len(original_bytes) > max_bytes:
        raise ValueError(f"file too large: {len(original_bytes)} bytes")

    # 3. Resize
    img = Image.open(BytesIO(original_bytes))
    img = img.convert("RGB")

    variant_keys = {}
    for label, (width, height) in SIZES.items():
        resized = img.copy()
        resized.thumbnail((width, height), Image.LANCZOS)
        buffer = BytesIO()
        resized.save(buffer, format="JPEG", quality=85)
        variant_key = f"variants/{user_id}/{label}/{raw_key.split('/')[-1]}"
        s3.put_object(
            Bucket=bucket,
            Key=variant_key,
            Body=buffer.getvalue(),
            ContentType="image/jpeg",
        )
        variant_keys[label] = variant_key

    # 4. Idempotency check — write to DynamoDB
    ttl = int(datetime.now(timezone.utc).timestamp()) + 86400 * 90
    try:
        table.put_item(
            Item={
                "object_key": raw_key,
                "user_id": user_id,
                "original_size": len(original_bytes),
                "content_type": content_type,
                "variants": variant_keys,
                "status": "COMPLETED",
                "processed_at": datetime.now(timezone.utc).isoformat(),
                "ttl": ttl,
            },
            ConditionExpression="attribute_not_exists(object_key)",
        )
    except dynamodb.meta.client.exceptions.ConditionalCheckFailedException:
        # Already processed — idempotent, skip
        print(f"duplicate event, skipping: {raw_key}")
        return

    # 5. SNS notification
    sns.publish(
        TopicArn=SNS_ARN,
        Subject="Image processing complete",
        Message=json.dumps({
            "user_id": user_id,
            "object_key": raw_key,
            "status": "COMPLETED",
            "variants": variant_keys,
        }),
    )
