from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "webhook-ingestor"
    version: str = "1.0.0"

    redis_url: str = "redis://localhost:6379/0"
    sqs_queue_url: str = ""
    aws_region: str = "ap-southeast-2"

    stripe_webhook_secret: str = ""
    github_webhook_secret: str = ""
    sendgrid_webhook_secret: str = ""

    class Config:
        env_file = ".env"
