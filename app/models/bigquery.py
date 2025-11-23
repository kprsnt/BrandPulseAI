import datetime
from pydantic import BaseModel, Field
from typing import Optional

class QueryResultRow(BaseModel):
    """
    Represents a single row in the BigQuery 'query_results' table.
    This model ensures type safety when handling data before insertion.
    """
    result_id: str
    query_id: str
    project_id: Optional[str] = None
    user_id: Optional[str] = None
    query_text: str
    query_timestamp: datetime.datetime
    model_name: str
    model_tier: Optional[str] = None
    raw_response: Optional[str] = None
    brand_mentioned: Optional[bool] = None
    brand_position: Optional[int] = None
    brand_context: Optional[str] = None
    sentiment: Optional[str] = None
    sentiment_score: Optional[float] = None
    processing_status: str
    error_message: Optional[str] = None

    class Config:
        # Pydantic v2 requires this to be explicit
        from_attributes = True
        # Make the model compatible with JSON serialization for BigQuery
        json_encoders = {
            datetime.datetime: lambda v: v.isoformat(),
        }
