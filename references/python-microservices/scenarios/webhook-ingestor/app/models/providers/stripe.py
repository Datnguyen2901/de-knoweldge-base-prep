from pydantic import BaseModel


class StripeEvent(BaseModel):
    id: str
    type: str
    data: dict
    created: int
    livemode: bool
