from pydantic import BaseModel, Field
from typing import Optional

class AnalysisResult(BaseModel):
    """
    Defines the structured data format for the output of the Analysis Engine.
    This model is used to validate the JSON response from the analysis LLM.
    """
    brand_mentioned: bool = Field(..., description="True if the brand was mentioned in the text.")
    sentiment: str = Field(..., description="Sentiment towards the brand. E.g., 'Positive', 'Negative', 'Neutral'.")
    sentiment_score: float = Field(..., description="A numeric sentiment score between -1.0 and 1.0.")
    brand_context: Optional[str] = Field(None, description="The sentence containing the brand mention.")
    brand_position: Optional[int] = Field(None, description="The paragraph number where the brand was first mentioned.")
