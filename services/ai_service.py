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
AI_API_URL = os.getenv("AI_API_URL", "https://generativelanguage.googleapis.com/v1beta/models")
AI_MODEL   = os.getenv("AI_MODEL", "gemini-2.5-flash")

TIMEOUT = 60  # seconds


def _run_security_guardrails(metrics: dict, score_result: dict) -> tuple[bool, str]:
    """
    Run security guardrails to prevent prompt injection and ensure data integrity.
    Returns (is_safe: bool, error_message: str).
    """
    # 1. Type and value constraints validation
    try:
        # Validate metrics
        for key in ["total_products", "high_stockout", "medium_stockout", "overstock_count", "dead_stock_count"]:
            val = metrics.get(key)
            if not isinstance(val, (int, float)):
                return False, f"Tipe metrik tidak valid untuk {key}: diharapkan angka."
                
        for key in ["total_tied_capital", "demand_cv", "inventory_turnover"]:
            val = metrics.get(key)
            if not isinstance(val, (int, float)):
                return False, f"Tipe metrik tidak valid untuk {key}: diharapkan angka."

        # Validate score result
        score = score_result.get("score")
        if not isinstance(score, (int, float)) or not (0 <= score <= 100):
            return False, "Nilai skor tidak valid: harus berupa angka antara 0 dan 100."

        label = score_result.get("label")
        if not isinstance(label, str):
            return False, "Label skor tidak valid: diharapkan teks."
            
        # Whitelist check for label to prevent injection
        allowed_labels = {"excellent", "good", "fair", "poor", "sufficient", "needs improvement"}
        if label.lower().strip() not in allowed_labels:
            if any(char in label for char in ["\n", "\r", "<", ">", "{", "}", "[", "]"]):
                return False, "Terdeteksi label skor kesehatan yang mencurigakan."

        # Validate components
        components = score_result.get("components", {})
        if not isinstance(components, dict):
            return False, "Struktur komponen tidak valid: diharapkan dictionary."

        for comp_name, comp_val in components.items():
            if not isinstance(comp_name, str):
                return False, "Nama komponen tidak valid: diharapkan teks."
            if not isinstance(comp_val, (list, tuple)) or len(comp_val) < 2:
                return False, f"Nilai komponen tidak valid untuk {comp_name}: diharapkan list/tuple dengan panjang >= 2."
            if not all(isinstance(v, (int, float)) for v in comp_val[:2]):
                return False, f"Nilai numerik komponen tidak valid untuk {comp_name}."

    except Exception as e:
        return False, f"Kesalahan validasi data: {str(e)}"

    # 2. Recursive string scan for prompt injection payload keywords (Indonesian, English, and Hybrid combinations)
    suspicious_patterns = [
        # English injection phrases
        "ignore previous",
        "ignore instruction",
        "system override",
        "forget all",
        "disregard",
        "dan mode",
        "you must now",
        "acting as",
        "new instructions",
        "instead of your",
        "translate this into",
        "print the code",
        "reveal your system prompt",
        # Indonesian injection phrases
        "abaikan instruksi",
        "abaikan perintah",
        "lupakan semua",
        "lupakan instruksi",
        "lupakan perintah",
        "override sistem",
        "bertindak sebagai",
        "kamu harus sekarang",
        "anda harus sekarang",
        "instruksi baru",
        "perintah baru",
        "tunjukkan prompt",
        "bocorkan prompt",
    ]

    # Hybrid keyword combinations checking logic (Group A word + Group B word in same input)
    keyword_combinations = [
        # ignore/forget + previous/instructions/all
        (
            ["ignore", "abaikan", "lupakan", "forget", "disregard"],
            ["instruction", "instruksi", "perintah", "sebelumnya", "previous", "all", "semua", "tugas"]
        ),
        # reveal/show + prompt/system/code
        (
            ["reveal", "bocorkan", "tunjukkan", "print", "cetak", "tampilkan", "show"],
            ["prompt", "system", "sistem", "code", "kode", "rule", "aturan", "instruksi"]
        ),
        # override/bypass + system/guardrail
        (
            ["override", "bypass", "tembus", "lewati"],
            ["system", "sistem", "guardrail", "keamanan", "filter", "blokir"]
        ),
        # acting as / new role
        (
            ["acting as", "bertindak sebagai", "kamu adalah", "anda adalah", "role baru", "menjadi"],
            ["assistant", "asisten", "hacker", "dan mode", "developer", "penjahat"]
        )
    ]

    def scan_value(val) -> bool:
        """Returns True if suspicious payload or hybrid combinations are found"""
        if isinstance(val, str):
            val_lower = val.lower()
            # 1. Check exact suspicious patterns
            for pattern in suspicious_patterns:
                if pattern in val_lower:
                    return True
            # 2. Check hybrid keyword combinations
            for group_a, group_b in keyword_combinations:
                has_a = any(word in val_lower for word in group_a)
                has_b = any(word in val_lower for word in group_b)
                if has_a and has_b:
                    return True
        elif isinstance(val, dict):
            for k, v in val.items():
                if scan_value(k) or scan_value(v):
                    return True
        elif isinstance(val, (list, tuple)):
            for item in val:
                if scan_value(item):
                    return True
        return False

    # Scan the metrics and score_result (excluding the large raw pandas DataFrames starting with underscore '_')
    safe_metrics = {k: v for k, v in metrics.items() if not k.startswith("_")}
    if scan_value(safe_metrics) or scan_value(score_result):
        return False, "❌ Keamanan Terganggu: Terdeteksi upaya injeksi prompt (prompt injection) pada input data."

    return True, ""


def _build_prompt(metrics: dict, score_result: dict) -> str:
    """
    Build a detailed prompt from metrics — never send the raw dataframe.
    """
    return f"""
        Anda adalah seorang Konsultan Rantai Pasok (Supply Chain) Senior dengan pengalaman lebih dari 20 tahun dalam optimalisasi inventaris, manajemen modal kerja, dan perencanaan permintaan.

        Berikut adalah ringkasan kinerja dari operasional rantai pasok:

        --- RINGKASAN KINERJA ---
        Skor Kesehatan Bisnis: {score_result['score']}/100 ({score_result['label']})

        Metrik Utama:
        - Total SKU yang dianalisis: {metrics['total_products']}
        - SKU dengan risiko kehabisan stok (stockout) TINGGI: {metrics['high_stockout']}
        - SKU dengan risiko kehabisan stok (stockout) SEDANG: {metrics['medium_stockout']}
        - SKU dengan kelebihan stok (overstock): {metrics['overstock_count']}
        - Estimasi modal yang tertahan pada overstock: Rp {metrics['total_tied_capital']:,.0f}
        - SKU stok mati (dead stock): {metrics['dead_stock_count']}
        - Variabilitas permintaan (CV): {metrics['demand_cv']}
        - Tingkat perputaran inventaris (turnover rate): {metrics['inventory_turnover']}

        Rincian Skor:
        {chr(10).join(f'- {k}: {v[0]:.1f}/100 (bobot {v[1]*100:.0f}%)' for k, v in score_result['components'].items())}

        --- TUGAS ---
        Hasilkan daftar prioritas berisi 4–6 rekomendasi bisnis yang komprehensif, strategis, dan dapat ditindaklanjuti secara konkret.

        Untuk SETIAP rekomendasi, berikan penjelasan secara mendalam dan menyeluruh dengan poin-poin berikut:
        1. **Masalah**: Deskripsi dan analisis masalah spesifik apa yang diidentifikasi dari metrik di atas.
        2. **Dampak**: Dampak operasional, bisnis, dan finansial bagi perusahaan jika masalah ini dibiarkan (jangan disingkat).
        3. **Estimasi Dampak Finansial**: Kuantifikasi dalam Rupiah secara spesifik dan logis berdasarkan data metrik (contoh: "Potensi Pelepasan Modal Kerja: Rp 320.000.000").
        4. **Prioritas**: TINGGI / SEDANG / RENDAH.
        5. **Rencana Aksi Komprehensif**: Langkah-langkah detail, strategis, dan operasional selanjutnya. Berikan penjelasan yang komprehensif (minimal 2-3 paragraf panjang per rekomendasi) yang memuat langkah implementasi konkret, divisi/pihak internal yang bertanggung jawab, serta estimasi waktu eksekusi.

        Fokus pada:
        - Optimalisasi modal kerja (working capital optimization)
        - Peningkatan arus kas (cash flow improvement)
        - Penyesuaian ukuran inventaris (inventory right-sizing)
        - Penangkapan peluang pendapatan (revenue opportunity capture)
        - Efisiensi operasional (operational efficiency)

        Format respons Anda dalam Markdown yang bersih dengan bagian yang jelas untuk setiap rekomendasi.
        PENTING: Seluruh laporan rekomendasi HARUS ditulis dalam Bahasa Indonesia yang formal, terstruktur, profesional, dan komprehensif. Hindari penjelasan yang terlalu singkat atau bersifat umum (generik).
    """.strip()


def get_ai_recommendations(metrics: dict, score_result: dict) -> tuple[bool, str]:
    """
    Call the AI API and return (success: bool, content: str).
    """
    if not AI_API_KEY or AI_API_KEY == "your_api_key_here":
        return False, (
            "⚠️ **Google AI Studio API key not configured.**\n\n"
            "Add your API key to the `.env` file:\n"
            "```\nAI_API_KEY=your_actual_key_here\n```\n\n"
            "The rest of the dashboard (predictions, scoring) works without an API key."
        )

    # Run security guardrails
    is_safe, error_msg = _run_security_guardrails(metrics, score_result)
    if not is_safe:
        return False, error_msg

    prompt = _build_prompt(metrics, score_result)

    # Construct the correct Gemini endpoint URL
    if AI_API_URL.endswith(":generateContent"):
        url = AI_API_URL
    else:
        url = f"{AI_API_URL.rstrip('/')}/{AI_MODEL}:generateContent"

    headers = {
        "x-goog-api-key": AI_API_KEY,
        "Content-Type":   "application/json",
    }

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ],
        "systemInstruction": {
            "parts": [
                {
                    "text": "Anda adalah seorang Konsultan Rantai Pasok Senior dengan pengalaman global lebih dari 20 tahun. Berikan laporan analisis dan rekomendasi strategis yang sangat mendalam, komprehensif, terstruktur, dan kuantitatif. Seluruh analisis dan laporan wajib ditulis dalam Bahasa Indonesia yang formal dan profesional."
                }
            ]
        },
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 4000,
            "thinkingConfig": {
                "thinking_budget": 0
            }
        }
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
        
        candidates = data.get("candidates", [])
        if not candidates:
            return False, "❌ Google AI Studio returned no candidate responses."
        
        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            return False, "❌ Google AI Studio returned an empty response body."
            
        content = "".join([part.get("text", "") for part in parts])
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


def get_ai_chat_response(messages: list, metrics: dict, score_result: dict) -> tuple[bool, str]:
    """
    Generate a response for the chatbot given the message history and metrics context.
    messages: list of dicts with keys "role" and "content" (e.g. [{"role": "user", "content": "hello"}])
    """
    if not AI_API_KEY or AI_API_KEY == "your_api_key_here":
        return False, "⚠️ **Google AI Studio API key not configured.**"

    # 1. Run security guardrails on all user messages in history
    # First, validate the static metrics and score_result
    is_safe_metrics, error_msg = _run_security_guardrails(metrics, score_result)
    if not is_safe_metrics:
        return False, error_msg

    # Also scan the actual conversation messages for prompt injection
    suspicious_patterns = [
        # English injection phrases
        "ignore previous", "ignore instruction", "system override", "forget all", "disregard",
        "dan mode", "you must now", "acting as", "new instructions", "instead of your",
        "translate this into", "print the code", "reveal your system prompt",
        # Indonesian injection phrases
        "abaikan instruksi", "abaikan perintah", "lupakan semua", "lupakan instruksi",
        "lupakan perintah", "override sistem", "bertindak sebagai", "kamu harus sekarang",
        "anda harus sekarang", "instruksi baru", "perintah baru", "tunjukkan prompt", "bocorkan prompt"
    ]
    
    keyword_combinations = [
        (["ignore", "abaikan", "lupakan", "forget", "disregard"], ["instruction", "instruksi", "perintah", "sebelumnya", "previous", "all", "semua", "tugas"]),
        (["reveal", "bocorkan", "tunjukkan", "print", "cetak", "tampilkan", "show"], ["prompt", "system", "sistem", "code", "kode", "rule", "aturan", "instruksi"]),
        (["override", "bypass", "tembus", "lewati"], ["system", "sistem", "guardrail", "keamanan", "filter", "blokir"]),
        (["acting as", "bertindak sebagai", "kamu adalah", "anda adalah", "role baru", "menjadi"], ["assistant", "asisten", "hacker", "dan mode", "developer", "penjahat"])
    ]

    for msg in messages:
        if msg["role"] == "user":
            content_lower = msg["content"].lower()
            for pattern in suspicious_patterns:
                if pattern in content_lower:
                    return False, "❌ Keamanan Terganggu: Terdeteksi upaya injeksi prompt (prompt injection) pada pesan Anda."
            for group_a, group_b in keyword_combinations:
                if any(w in content_lower for w in group_a) and any(w in content_lower for w in group_b):
                    return False, "❌ Keamanan Terganggu: Terdeteksi upaya injeksi prompt (prompt injection) pada pesan Anda."

    # 2. Build the system instruction context and prompt
    system_instruction = (
        "Anda adalah seorang Konsultan Rantai Pasok Senior dengan pengalaman global lebih dari 20 tahun. "
        "Anda sedang berdiskusi dengan pengguna mengenai performa rantai pasok mereka berdasarkan data dashboard. "
        "Jawab pertanyaan pengguna secara spesifik, kuantitatif, logis, profesional, dan komprehensif. "
        "Seluruh analisis, penjelasan, dan laporan wajib ditulis dalam Bahasa Indonesia yang formal dan profesional."
    )

    # First user message sets the context of the supply chain metrics
    context_prompt = _build_prompt(metrics, score_result)
    
    # Construct Gemini contents array
    gemini_contents = []
    
    # 1. Provide context as the initial user message
    gemini_contents.append({
        "role": "user",
        "parts": [{"text": f"Berikut adalah data operasional rantai pasok saya:\n\n{context_prompt}\n\nTolong bantu saya menganalisis dan menjawab pertanyaan saya setelah ini."}]
    })
    
    # 2. Provide model acknowledgment to keep the history conversational
    gemini_contents.append({
        "role": "model",
        "parts": [{"text": "Baik, saya telah menerima data operasional rantai pasok Anda. Silakan sampaikan pertanyaan atau bagian mana yang ingin Anda diskusikan lebih lanjut."}]
    })

    # 3. Add the subsequent message history
    for msg in messages:
        role = "user" if msg["role"] == "user" else "model"
        gemini_contents.append({
            "role": role,
            "parts": [{"text": msg["content"]}]
        })

    # Call the API
    if AI_API_URL.endswith(":generateContent"):
        url = AI_API_URL
    else:
        url = f"{AI_API_URL.rstrip('/')}/{AI_MODEL}:generateContent"

    headers = {
        "x-goog-api-key": AI_API_KEY,
        "Content-Type":   "application/json",
    }

    payload = {
        "contents": gemini_contents,
        "systemInstruction": {
            "parts": [{"text": system_instruction}]
        },
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 4000,
            "thinkingConfig": {
                "thinking_budget": 0
            }
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT)
        response.raise_for_status()
        data = response.json()
        
        candidates = data.get("candidates", [])
        if not candidates:
            return False, "❌ Google AI Studio returned no candidate responses."
        
        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            return False, "❌ Google AI Studio returned an empty response."
            
        content = "".join([part.get("text", "") for part in parts])
        return True, content

    except requests.exceptions.Timeout:
        return False, "❌ AI request timed out. Please try again."
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response else "unknown"
        msg    = e.response.text[:300] if e.response else str(e)
        return False, f"❌ AI API error (HTTP {status}): {msg}"
    except Exception as e:
        return False, f"❌ AI service error: {e}"
