import json
from unittest.mock import patch, MagicMock
from io import BytesIO

from PIL import Image

from lambda.handler import lambda_handler


def _make_jpeg_bytes(size=(300, 300)):
    buf = BytesIO()
    Image.new("RGB", size, color="red").save(buf, format="JPEG")
    return buf.getvalue()


@patch("lambda.handler.s3")
@patch("lambda.handler.table")
@patch("lambda.handler.sns")
def test_happy_path(mock_sns, mock_table, mock_s3):
    # Mock S3 get_object
    mock_s3.get_object.return_value = {
        "Body": BytesIO(_make_jpeg_bytes()),
        "ContentType": "image/jpeg",
    }

    # Mock DynamoDB ConditionExpression ok
    mock_table.put_item.return_value = {}

    # Mock SNS
    mock_sns.publish.return_value = {}

    event = {
        "Records": [
            {
                "body": json.dumps({
                    "Records": [
                        {
                            "s3": {
                                "bucket": {"name": "test-bucket"},
                                "object": {"key": "raw/user123/photo.jpg"},
                            }
                        }
                    ]
                })
            }
        ]
    }

    lambda_handler(event, MagicMock())

    assert mock_s3.put_object.call_count == 3  # 3 variants
    mock_table.put_item.assert_called_once()
    mock_sns.publish.assert_called_once()


@patch("lambda.handler.s3")
def test_skips_on_duplicate(mock_s3):
    mock_s3.get_object.return_value = {
        "Body": BytesIO(_make_jpeg_bytes()),
        "ContentType": "image/jpeg",
    }

    # Mock DynamoDB ConditionExpression fails
    from botocore.exceptions import ClientError
    error = ClientError({"Error": {"Code": "ConditionalCheckFailedException"}}, "PutItem")
    mock_table = MagicMock()
    mock_table.put_item.side_effect = error

    with patch("lambda.handler.table", mock_table):
        event = {
            "Records": [
                {
                    "body": json.dumps({
                        "Records": [
                            {
                                "s3": {
                                    "bucket": {"name": "test-bucket"},
                                    "object": {"key": "raw/user123/photo.jpg"},
                                }
                            }
                        ]
                    })
                }
            ]
        }
        lambda_handler(event, MagicMock())

    # Should not retry or notify
    assert mock_s3.put_object.call_count == 0
