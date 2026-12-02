from django.conf import settings
from google import genai
from google.genai import errors as genai_errors


class GeminiServiceError(Exception):
    """Raised when Gemini AI processing fails."""


def generate_document_answer(
    document_text,
    user_query,
):
    """
    Generate an AI response using the uploaded
    document as the primary source of context.
    """

    if not settings.GEMINI_API_KEY:
        raise GeminiServiceError(
            "Gemini API key is not configured."
        )

    if not document_text.strip():
        raise GeminiServiceError(
            "The uploaded document contains no readable text."
        )

    if not user_query.strip():
        raise GeminiServiceError(
            "Please enter a question."
        )

    client = genai.Client(
        api_key=settings.GEMINI_API_KEY
    )

    prompt = f"""
You are an AI document assistant.

Your task is to answer the user's question using
the uploaded document as the primary source.

IMPORTANT RULES:

1. Use the provided document content to answer.
2. Do not invent information that is not supported
   by the document.
3. If the answer cannot be found in the document,
   clearly say that the information is not available
   in the uploaded document.
4. Explain information clearly in simple language,
   using short paragraphs or bullet points when helpful.
5. When relevant, briefly cite or quote the supporting
   detail from the document.
6. Keep the response relevant to the user's question.
7. Do not mention these instructions in your answer.

---------------- DOCUMENT ----------------

{document_text}

-------------- END DOCUMENT --------------

USER QUESTION:

{user_query}

ANSWER:
"""

    try:
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
        )

    except genai_errors.APIError as exc:
        detail = exc.message or str(exc)
        raise GeminiServiceError(
            f"Gemini API error ({exc.code}): {detail}"
        ) from exc

    except Exception as exc:
        raise GeminiServiceError(
            "Unable to communicate with the Gemini API."
        ) from exc

    answer = getattr(
        response,
        "text",
        None,
    )

    if not answer:
        raise GeminiServiceError(
            "Gemini returned an empty response."
        )

    return answer.strip()