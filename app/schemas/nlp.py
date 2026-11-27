from pydantic import BaseModel, Field


class NLPRequest(BaseModel):
    text: str = Field(
        min_length=1,
        description="Text extracted from an uploaded document"
    )