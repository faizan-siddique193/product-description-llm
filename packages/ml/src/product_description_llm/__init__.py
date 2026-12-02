"""Core ML package for curated data processing, prompt parity, scoring, and eval."""

from product_description_llm.formatting import build_messages, format_user_prompt

__all__ = ["build_messages", "format_user_prompt"]


def main() -> None:
    print("Hello from product-description-llm!")
