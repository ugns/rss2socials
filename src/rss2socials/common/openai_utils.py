import os
import grapheme
from openai import OpenAI
from typing import Optional
import logging

__all__ = [
    "DEFAULT_OPENAI_MODEL",
    "generate_summary",
    "resolve_openai_model",
]

DEFAULT_OPENAI_MODEL = "gpt-6.1-terra"

POST_INSTRUCTIONS_TEMPLATE = """
Generate a {platform} post for this article URL.

The post must:
- Be under {max_graphemes} graphemes/characters
- Be written in the first person
- Use a friendly, engaging tone
- Contain no more than three hashtags
- Entice the audience to click on the link without revealing all content

Use an engaging, appropriate tone for {platform} postings.

Do not include the link itself in the post if needed to keep under graphemes limit;
it will be added automatically as an external social card.

If the linked content is inappropriate, offensive, broken, or otherwise unsuitable for public sharing,
respond only with: 'Content not suitable for posting'.
"""


def validate_openai_env() -> None:
    """Raise an error if required OpenAI environment variables are missing."""
    required_vars = ["OPENAI_API_KEY"]
    missing = [var for var in required_vars if not os.getenv(var)]
    if missing:
        raise EnvironmentError(
            f"Missing required OpenAI environment variables: {', '.join(missing)}")


def resolve_openai_model(model: Optional[str] = None) -> str:
    """
    Resolve the OpenAI model to use for summary generation.

    Preference order: explicit argument, OPENAI_MODEL environment variable,
    then DEFAULT_OPENAI_MODEL.
    """
    if model and model.strip():
        return model.strip()
    env_model = os.getenv("OPENAI_MODEL")
    if env_model and env_model.strip():
        return env_model.strip()
    return DEFAULT_OPENAI_MODEL


def generate_summary(
    platform: str,
    link: str,
    max_graphemes: int = 300,
    max_retries: int = 3,
    model: Optional[str] = None
) -> Optional[str]:
    """
    Generate a summary for a blog post using OpenAI, ensuring it fits within a grapheme limit.

    Args:
        platform: The name of the platform (e.g., 'Bluesky').
        link: The URL to summarize.
        max_graphemes: Maximum allowed graphemes in the summary.
        max_retries: Number of times to retry if the summary is too long.
        model: OpenAI model name. Defaults to OPENAI_MODEL or gpt-6.1-terra.

    Returns:
        The generated summary string, or None if content is not suitable for posting.
    Raises:
        EnvironmentError: If the OpenAI API key is missing.
        RuntimeError: If OpenAI does not return any output after retries.
    """
    validate_openai_env()
    api_key = os.getenv("OPENAI_API_KEY")
    client = OpenAI(api_key=api_key)
    resolved_model = resolve_openai_model(model)
    output: Optional[str] = None
    for attempt in range(1, max_retries + 1):
        response = client.responses.create(
            model=resolved_model,
            instructions=POST_INSTRUCTIONS_TEMPLATE.format(
                platform=platform, max_graphemes=max_graphemes),
            tools=[{"type": "web_search_preview"}],
            input=link
        )
        output = getattr(response, "output_text", None)
        if output is not None:
            output = output.strip()
        if output == "Content not suitable for posting":
            logging.info("[OpenAI] Content flagged as unsuitable for posting. Skipping.")
            return None
        if output is not None and grapheme.length(output) <= max_graphemes:
            return output
        elif output is not None:
            logging.debug(
                f"[OpenAI] Output too long ({grapheme.length(output)} graphemes), retrying ({attempt}/{max_retries})...")
    if output is not None:
        graphemes_list = [g for g in grapheme.graphemes(
            output) if isinstance(g, str) and g is not None]
        truncated = ''.join(graphemes_list[:max_graphemes])
        logging.warning(
            f"[OpenAI] Output still too long after {max_retries} retries, truncating to {max_graphemes} graphemes.")
        return truncated
    else:
        raise RuntimeError("OpenAI did not return any output after retries.")
