from google import genai
from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL, GROQ_FALLBACK_MODELS, GEMINI_API_KEY, GEMINI_MODEL
from utils.logger import log_checkpoint


def chat_with_fallback(messages: list[dict], temperature: float = 0.3) -> str:
    """
    Tries Groq models in order, then Gemini as the final fallback.
    Skips a model on 429, 413, decommissioned, or empty response.
    Raises RuntimeError only if all providers fail.
    """
    groq_models = [GROQ_MODEL] + GROQ_FALLBACK_MODELS
    client = Groq(api_key=GROQ_API_KEY)

    for i, model in enumerate(groq_models):
        next_label = groq_models[i + 1] if i + 1 < len(groq_models) else f"gemini:{GEMINI_MODEL}"
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
            )
            content = response.choices[0].message.content
            if not content or not content.strip():
                log_checkpoint(
                    f"Switching model — {model} returned empty response",
                    {"tried": model, "next": next_label},
                )
                continue
            if i > 0:
                log_checkpoint(
                    f"Model Fallback — using {model}",
                    {"reason": f"{groq_models[i - 1]} unavailable", "fallback": model},
                )
            return content.strip()
        except Exception as e:
            err_str = str(e)
            is_skippable = (
                "429" in err_str
                or "rate_limit_exceeded" in err_str
                or "Rate limit" in err_str
                or "model_decommissioned" in err_str
                or "has been decommissioned" in err_str
                or "413" in err_str
                or "Request too large" in err_str
            )
            if is_skippable:
                log_checkpoint(
                    f"Switching model — {model} unavailable",
                    {"tried": model, "next": next_label, "reason": err_str[:120]},
                )
                continue
            raise RuntimeError(f"Groq API error ({model}): {e}") from e

    # --- Gemini fallback ---
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
        raise RuntimeError(
            "All Groq models are unavailable and no GEMINI_API_KEY is set. "
            "Add your Gemini API key to .env to enable the Gemini fallback."
        )

    try:
        log_checkpoint(
            f"All Groq models exhausted — falling back to Gemini ({GEMINI_MODEL})",
            {"models_tried": groq_models},
        )
        gemini_client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = "\n".join(m["content"] for m in messages if m["role"] == "user")
        response = gemini_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=genai.types.GenerateContentConfig(temperature=temperature),
        )
        return response.text.strip()
    except Exception as e:
        raise RuntimeError(f"Gemini API error ({GEMINI_MODEL}): {e}") from e
