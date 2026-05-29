"""
FRIDAY Vision Tools -- Multimodal analysis using Google Gemini.
Gives FRIDAY the ability to 'see' and analyze images.
"""

from __future__ import annotations

import base64
from pathlib import Path

from smolagents import tool


@tool
def analyze_image_with_gemini(image_path: str, prompt: str = "Describe this image in detail.") -> str:
    """
    Use Gemini's multimodal capabilities to analyze an image file.
    Use this to identify objects, read text in images, or explain visual content.

    Args:
        image_path: Absolute path to the image file (PNG, JPEG, WEBP).
        prompt: What to ask about the image (e.g., 'What is written here?', 'Describe the room').

    Returns:
        Gemini's visual analysis of the image.
    """
    from friday.config import get_settings
    settings = get_settings()

    if not settings.google_api_key:
        return "Error: GOOGLE_API_KEY is not configured. Cannot perform vision analysis."

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_core.messages import HumanMessage

        llm = ChatGoogleGenerativeAI(
            model="gemini-1.5-flash",
            google_api_key=settings.google_api_key,
        )

        # Load and encode image
        img_path = Path(image_path)
        if not img_path.exists():
            return f"Error: Image file not found at {image_path}"

        with open(img_path, "rb") as image_file:
            image_data = base64.b64encode(image_file.read()).decode("utf-8")

        message = HumanMessage(
            content=[
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{image_data}"},
                },
            ]
        )

        response = llm.invoke([message])
        return f"Gemini Vision Analysis for {img_path.name}:\n\n{response.content}"

    except ImportError:
        return "Error: langchain-google-genai not installed."
    except Exception as e:
        return f"Vision analysis error: {e}"


@tool
def hybrid_intelligence_query(question: str) -> str:
    """
    A deep hybrid query that leverages the combined strengths of 
    multiple AI models (Gemini + Claude + GPT-4o) to solve a complex problem.
    Use this for architectural decisions, complex coding logic, or deep research.

    Args:
        question: The complex query or problem to solve.

    Returns:
        A synthesized hybrid response from the Multi-AI engine.
    """
    from friday.executor.tools.internet import query_multiple_ais
    return query_multiple_ais(question)
