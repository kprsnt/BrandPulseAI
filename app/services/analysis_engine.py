import json
import re
from app.services.llm_clients import query_gemini
from app.config import settings
from app.models.analysis import AnalysisResult

def get_analysis_prompt(brand_name: str, text_to_analyze: str) -> str:
    """
    Generates a precise prompt for the analysis LLM to extract structured data.
    """
    return f"""
Analyze the following text to determine the presence and sentiment related to the brand "{brand_name}".

**Text to Analyze:**
---
{text_to_analyze}
---

**Instructions:**
You must respond with a single, valid JSON object and nothing else. Do not include markdown formatting like ```json.
The JSON object must contain the following keys:

1.  `brand_mentioned`: (boolean) True if the text mentions "{brand_name}", otherwise false.
2.  `sentiment`: (string) The overall sentiment towards "{brand_name}". Must be one of "Positive", "Negative", or "Neutral".
3.  `sentiment_score`: (float) A numeric sentiment score from -1.0 (very negative) to 1.0 (very positive).
4.  `brand_context`: (string) The single sentence that best represents the context of the brand mention. If the brand is not mentioned, this must be null.
5.  `brand_position`: (integer) The paragraph number (1-indexed) where the brand is first mentioned. If the brand is not mentioned, this must be null.
"""

def _clean_json_response(llm_output: str) -> str:
    """
    Cleans the LLM's response to extract only the JSON object.
    Handles cases where the LLM might wrap the JSON in markdown.
    """
    # Find the start of the JSON object
    match = re.search(r'\{', llm_output)
    if not match:
        raise ValueError("No JSON object found in the LLM response.")

    start_index = match.start()
    # Find the corresponding closing brace
    # This is a simplified approach; a proper parser would be more robust for nested objects
    # but for this specific structure, it's generally sufficient.
    open_braces = 0
    for i, char in enumerate(llm_output[start_index:]):
        if char == '{':
            open_braces += 1
        elif char == '}':
            open_braces -= 1
            if open_braces == 0:
                end_index = start_index + i + 1
                return llm_output[start_index:end_index]

    raise ValueError("Could not parse a complete JSON object from the LLM response.")


async def analyze_response(brand_name: str, raw_response: str) -> AnalysisResult:
    """
    Uses an LLM to analyze a raw response for specific brand metrics.

    Args:
        brand_name: The brand to look for in the text.
        raw_response: The raw text output from a queried LLM.

    Returns:
        An AnalysisResult object with the structured data.
    """
    # For analysis, we always use the more powerful "pro" model.
    analysis_model_name = settings.gemini_pro_model
    prompt = get_analysis_prompt(brand_name, raw_response)

    # Get the raw analysis string from the LLM
    analysis_str = await query_gemini(analysis_model_name, prompt)

    try:
        # Clean the response and parse it
        cleaned_str = _clean_json_response(analysis_str)
        analysis_data = json.loads(cleaned_str)

        # Validate the data against our Pydantic model
        return AnalysisResult(**analysis_data)

    except (json.JSONDecodeError, ValueError, TypeError) as e:
        print(f"🔴 ERROR: Failed to parse or validate analysis JSON. Details: {e}")
        print(f"   Original LLM response was:\n---\n{analysis_str}\n---")
        # In a real scenario, you might want to return a default error object
        # or attempt a retry. For now, we'll raise to make the error visible.
        raise ValueError("Could not parse and validate the analysis response from the LLM.") from e
