from pydantic import BaseModel, Field

class QueryRequest(BaseModel):
    """
    Defines the structure for an incoming query request from a user.
    """
    brand_name: str = Field(..., description="The brand name to analyze in the LLM responses.")
    query_text: str = Field(..., description="The exact text to be queried against the LLMs.")
    project_id: str = Field(..., description="The ID of the project this query belongs to.")
    user_id: str = Field(..., description="The ID of the user initiating the query.")
