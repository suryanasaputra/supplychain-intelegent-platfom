"""
AI Service
Sends summarised supply chain metrics to an AI Cloud API
and returns a structured consultant report.
"""

import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_API_URL = os.getenv("AI_API_URL", "https://api.openai.com/v1/chat/completions")
AI_MODEL   = os.getenv("AI_MODEL", "gpt-4o-mini")

TIMEOUT = 60  # seconds


def _build_prompt(metrics: dict, score_result: dict) -> str:
    """
    Build a concise prompt from metrics — never send the raw dataframe.
    """
    return f"""
You are a Senior Supply Chain Consultant with 20+ years of experience in inventory optimization,
working capital management, and demand planning.

Below is a summarized performance snapshot of a supply chain operation:

--- PERFORMANCE SNAPSHOT ---
Business Health Score: {score_result['score']}/100 ({score_result['label']})

Key Metrics:
- Total SKUs analyzed: {metrics['total_products']}
- SKUs at HIGH stockout risk: {metrics['high_stockout']}
- SKUs at MEDIUM stockout risk: {metrics['medium_stockout']}
- Overstocked SKUs: {metrics['overstock_count']}
- Estimated capital tied in overstock: Rp {metrics['total_tied_capital']:,.0f}
- Dead stock SKUs: {metrics['dead_stock_count']}
- Demand variability (CV): {metrics['demand_cv']}
- Inventory turnover rate: {metrics['inventory_turnover']}

Score Breakdown:
{chr(10).join(f'- {k}: {v[0]:.1f}/100 (weight {v[1]*100:.0f}%)' for k, v in score_result['components'].items())}

--- TASK ---
Generate a prioritized list of 4–6 actionable business recommendations.

For EACH recommendation, provide:
1. **Problem**: What specific issue was identified
2. **Impact**: Business impact if not addressed
3. **Estimated Financial Impact**: Quantify in Rupiah (e.g., "Potential Working Capital Released: Rp 320,000,000")
4. **Priority**: HIGH / MEDIUM / LOW
5. **Suggested Action**: Concrete next step (1–2 sentences)

Focus on:
- Working capital optimization
- Cash flow improvement
- Inventory right-sizing
- Revenue opportunity capture
- Operational efficiency

Format your response in clean Markdown with clear sections per recommendation.
Be specific, quantitative, and business-oriented. Avoid generic advice.
""".strip()


def get_ai_recommendations(metrics: dict, score_result: dict) -> tuple[bool, str]:
    """
    Call the AI API and return (success: bool, content: str).
    """
    if not AI_API_KEY or AI_API_KEY == "your_api_key_here":
        return False, (
            "⚠️ **AI API key not configured.**\n\n"
            "Add your API key to the `.env` file:\n"
            "```\nAI_API_KEY=your_actual_key_here\n```\n\n"
            "The rest of the dashboard (predictions, scoring) works without an API key."
        )

    prompt = _build_prompt(metrics, score_result)

    headers = {
        "Authorization": f"Bearer {AI_API_KEY}",
        "Content-Type":  "application/json",
    }

    payload = {
        "model": AI_MODEL,
        "messages": [
            {
                "role":    "system",
                "content": "You are a Senior Supply Chain Consultant. Provide precise, quantitative, and actionable recommendations."
            },
            {
                "role":    "user",
                "content": prompt,
            }
        ],
        "temperature": 0.4,
        "max_tokens":  1800,
    }

    try:
        response = requests.post(
            AI_API_URL,
            headers=headers,
            json=payload,
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        data    = response.json()
        content = data["choices"][0]["message"]["content"]
        return True, content

    except requests.exceptions.Timeout:
        return False, "❌ AI request timed out. Please try again."
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response else "unknown"
        msg    = e.response.text[:300] if e.response else str(e)
        return False, f"❌ AI API error (HTTP {status}): {msg}"
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        return False, f"❌ Unexpected AI response format: {e}"
    except Exception as e:
        return False, f"❌ AI service error: {e}"
