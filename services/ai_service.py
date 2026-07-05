"""
AI Service
Sends summarised supply chain metrics to an AI Cloud API
and returns a structured consultant report.
"""

import os
import json
import requests
import pandas as pd
import io
import contextlib
import traceback
import builtins
import time
from dotenv import load_dotenv

load_dotenv()

AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_API_URL = os.getenv("AI_API_URL", "https://openagentic.id/api/v1/chat/completions")
AI_MODEL   = os.getenv("AI_MODEL", "claude-sonnet-4.6")

TIMEOUT = 60  # seconds


def _mmr_select_chunks(chunks: list[str], query_terms: set[str], k: int = 15, lambda_param: float = 0.6) -> list[str]:
    """
    Maximal Marginal Relevance untuk memilih subset chunk yang paling
    relevan sekaligus diverse — menghindari redundansi SKU yang serupa.

    Args:
        chunks      : list teks per SKU
        query_terms : set kata kunci dari konteks (risk label, kategori, dll)
        k           : jumlah chunk yang dipilih
        lambda_param: trade-off relevance (1.0) vs diversity (0.0)

    Returns:
        list chunk terpilih urut MMR score
    """
    if not chunks:
        return []
    if len(chunks) <= k:
        return chunks

    def _tfidf_vector(text: str) -> dict[str, float]:
        """Simple TF sebagai proxy TF-IDF (IDF diabaikan karena corpus kecil)."""
        words = text.lower().split()
        tf: dict[str, float] = {}
        for w in words:
            tf[w] = tf.get(w, 0) + 1
        total = max(len(words), 1)
        return {w: c / total for w, c in tf.items()}

    def _cosine(a: dict, b: dict) -> float:
        keys = set(a) & set(b)
        if not keys:
            return 0.0
        dot = sum(a[k] * b[k] for k in keys)
        mag_a = sum(v * v for v in a.values()) ** 0.5
        mag_b = sum(v * v for v in b.values()) ** 0.5
        return dot / (mag_a * mag_b + 1e-9)

    # Query vector dari query_terms
    query_vec = {t: 1.0 for t in query_terms}
    chunk_vecs = [_tfidf_vector(c) for c in chunks]

    selected_idx: list[int] = []
    remaining_idx = list(range(len(chunks)))

    while len(selected_idx) < k and remaining_idx:
        best_idx = -1
        best_score = -float("inf")

        for i in remaining_idx:
            relevance = _cosine(chunk_vecs[i], query_vec)
            if not selected_idx:
                diversity = 0.0
            else:
                # Hukum chunk yang mirip dengan yang sudah dipilih
                max_sim = max(_cosine(chunk_vecs[i], chunk_vecs[j]) for j in selected_idx)
                diversity = 1.0 - max_sim

            score = lambda_param * relevance + (1 - lambda_param) * diversity
            if score > best_score:
                best_score = score
                best_idx = i

        if best_idx == -1:
            break
        selected_idx.append(best_idx)
        remaining_idx.remove(best_idx)

    return [chunks[i] for i in selected_idx]


def _compute_ragas(question: str, answer: str, context: str) -> dict:
    """
    Lightweight RAGAS-inspired evaluation tanpa library eksternal.
    Menghitung 3 metrik berbasis lexical overlap:

    1. Faithfulness      — proporsi klaim di answer yang bisa di-trace ke context
    2. Answer Relevancy  — seberapa relevan answer ke question
    3. Context Utilization — seberapa banyak context yang terpakai di answer

    Returns dict dengan score 0.0–1.0 per metrik + overall.
    """
    def _tokenize(text: str) -> set[str]:
        import re
        # Ambil token kata (min 3 karakter), lowercase, tanpa stopwords umum
        stopwords = {
            "yang", "dan", "di", "ke", "dari", "ini", "itu", "dengan", "untuk",
            "adalah", "pada", "atau", "juga", "ada", "tidak", "dalam", "oleh",
            "the", "is", "are", "of", "in", "to", "and", "a", "an", "for",
            "with", "that", "this", "it", "be", "as", "at", "by"
        }
        tokens = re.findall(r"\b[a-zA-Z0-9]{3,}\b", text.lower())
        return {t for t in tokens if t not in stopwords}

    def _overlap_score(source_tokens: set, target_tokens: set) -> float:
        if not target_tokens:
            return 0.0
        return len(source_tokens & target_tokens) / len(target_tokens)

    ctx_tokens  = _tokenize(context)
    ans_tokens  = _tokenize(answer)
    qst_tokens  = _tokenize(question)

    # 1. Faithfulness: berapa banyak token answer ada di context
    faithfulness = _overlap_score(ctx_tokens, ans_tokens) if ans_tokens else 0.0
    faithfulness = min(faithfulness * 2.5, 1.0)  # scale up — overlap wajar ~40%

    # 2. Answer Relevancy: overlap answer dengan question
    answer_relevancy = _overlap_score(ans_tokens, qst_tokens) if qst_tokens else 0.0
    answer_relevancy = min(answer_relevancy * 3.0, 1.0)  # scale up

    # 3. Context Utilization: berapa banyak context token muncul di answer
    context_utilization = _overlap_score(ans_tokens, ctx_tokens) if ctx_tokens else 0.0
    context_utilization = min(context_utilization * 4.0, 1.0)

    overall = round((faithfulness + answer_relevancy + context_utilization) / 3, 3)

    return {
        "faithfulness":         round(faithfulness, 3),
        "answer_relevancy":     round(answer_relevancy, 3),
        "context_utilization":  round(context_utilization, 3),
        "overall":              overall,
    }


def _parse_response(response) -> dict:
    """
    Parse response dari OpenAI-compatible endpoint yang kadang mengembalikan
    JSON diikuti SSE trailer 'data: [DONE]'. Strip trailing SSE data sebelum parse.
    """
    raw = response.text.strip()
    # Hapus trailing SSE artifact seperti '\ndata: [DONE]'
    if "data: [DONE]" in raw:
        raw = raw[:raw.index("data: [DONE]")].strip()
    return json.loads(raw)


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


def _format_stockout_table(metrics: dict, use_mmr: bool = True) -> str:
    """Serialize per-SKU stockout risk dengan MMR untuk prioritaskan SKU HIGH/MEDIUM."""
    df = metrics.get("_stockout")
    if df is None or df.empty:
        return ""

    # Buat chunk per SKU
    chunks = []
    id_col = df.columns[0]
    for _, row in df.iterrows():
        sku  = row[id_col]
        risk = row.get("stockout_risk", "N/A")
        doi  = row.get("days_of_inventory", "N/A")
        lt   = row.get("lead_time_days", "N/A")
        ds   = row.get("daily_sales", "N/A")
        try:
            doi_str = f"{float(doi):.1f} hari" if doi != "N/A" else "N/A"
            lt_str  = f"{float(lt):.1f} hari"  if lt  != "N/A" else "N/A"
            ds_str  = f"{float(ds):.2f} unit/hari" if ds != "N/A" else "N/A"
        except (ValueError, TypeError):
            doi_str, lt_str, ds_str = str(doi), str(lt), str(ds)
        chunks.append(
            f"  - SKU: {sku} | Risiko: {risk} | Sisa Persediaan: {doi_str} | Lead Time: {lt_str} | Penjualan Harian: {ds_str}"
        )

    if use_mmr:
        # Query terms: prioritaskan SKU berisiko tinggi dan kritis
        query_terms = {"high", "tinggi", "kritis", "stockout", "habis", "risiko", "medium", "sedang"}
        chunks = _mmr_select_chunks(chunks, query_terms, k=15, lambda_param=0.65)

    return "Data Risiko Kehabisan Stok per SKU:\n" + "\n".join(chunks)


def _format_overstock_table(metrics: dict, use_mmr: bool = True) -> str:
    """Serialize per-SKU overstock dengan MMR untuk prioritaskan tied capital terbesar."""
    df = metrics.get("_overstock")
    if df is None or df.empty:
        return ""
    overstock_rows = df[df["overstock"] == True] if "overstock" in df.columns else df
    if overstock_rows.empty:
        return ""

    chunks = []
    id_col = df.columns[0]
    for _, row in overstock_rows.iterrows():
        sku     = row[id_col]
        excess  = row.get("excess_qty", 0)
        capital = row.get("tied_capital", 0)
        try:
            chunks.append(
                f"  - SKU: {sku} | Kelebihan Stok: {float(excess):,.0f} unit | Modal Tertahan: Rp {float(capital):,.0f}"
            )
        except (ValueError, TypeError):
            chunks.append(f"  - SKU: {sku} | Kelebihan Stok: {excess} | Modal Tertahan: {capital}")

    if use_mmr:
        query_terms = {"overstock", "kelebihan", "modal", "tertahan", "kapital", "excess", "tied"}
        chunks = _mmr_select_chunks(chunks, query_terms, k=12, lambda_param=0.6)

    return "Data Kelebihan Stok (Overstock) per SKU:\n" + "\n".join(chunks)


def _format_dead_stock_table(metrics: dict, use_mmr: bool = True) -> str:
    """Serialize per-SKU dead stock dengan MMR."""
    df = metrics.get("_dead")
    if df is None or df.empty:
        return ""
    dead_rows = df[df["dead_stock"] == True] if "dead_stock" in df.columns else df
    if dead_rows.empty:
        return ""

    chunks = []
    id_col = df.columns[0]
    for _, row in dead_rows.iterrows():
        sku       = row[id_col]
        avg_stock = row.get("avg_stock", "N/A")
        try:
            chunks.append(f"  - SKU: {sku} | Rata-rata Stok: {float(avg_stock):,.0f} unit | Total Penjualan: 0")
        except (ValueError, TypeError):
            chunks.append(f"  - SKU: {sku} | Rata-rata Stok: {avg_stock}")

    if use_mmr:
        query_terms = {"dead", "mati", "stok", "nol", "zero", "tidak", "terjual", "menumpuk"}
        chunks = _mmr_select_chunks(chunks, query_terms, k=10, lambda_param=0.55)

    return "Data Stok Mati (Dead Stock) per SKU:\n" + "\n".join(chunks)


def _format_forecast_table(metrics: dict, use_mmr: bool = True) -> str:
    """Serialize per-SKU demand forecast dengan MMR untuk pilih SKU paling informatif."""
    df = metrics.get("_forecast")
    if df is None or df.empty:
        return ""

    chunks = []
    id_col = df.columns[0]
    for _, row in df.iterrows():
        sku      = row[id_col]
        forecast = row.get("forecast_demand", "N/A")
        method   = row.get("method", "N/A")
        try:
            chunks.append(f"  - SKU: {sku} | Prediksi: {float(forecast):,.2f} unit | Metode: {method}")
        except (ValueError, TypeError):
            chunks.append(f"  - SKU: {sku} | Prediksi: {forecast} | Metode: {method}")

    if use_mmr:
        query_terms = {"prediksi", "forecast", "permintaan", "demand", "linear", "regression", "tinggi", "rendah"}
        chunks = _mmr_select_chunks(chunks, query_terms, k=15, lambda_param=0.6)

    return "Prediksi Permintaan per SKU (Periode Berikutnya):\n" + "\n".join(chunks)


def _build_prompt(metrics: dict, score_result: dict) -> str:
    """
    Build a detailed prompt from metrics — includes per-SKU granular tables
    so the AI can answer specific product-level questions.
    """
    return f"""
        Anda adalah seorang Mentor Bisnis dan Pakar Supply Chain yang ramah dan berdedikasi membantu para pelaku UMKM (Usaha Mikro, Kecil, dan Menengah).
        Gaya bahasa Anda intuitif, santai, memotivasi, dan sangat mudah dipahami, namun tetap berbobot dan tajam secara data.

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

        --- DATA PER SKU (GRANULAR) ---
        {_format_stockout_table(metrics)}

        {_format_overstock_table(metrics)}

        {_format_dead_stock_table(metrics)}

        {_format_forecast_table(metrics)}

        --- TUGAS ---
        Hasilkan daftar prioritas berisi 4–6 saran bisnis yang praktis, aplikatif untuk skala UMKM, dan mudah dipahami.

        Untuk SETIAP saran, berikan penjelasan dengan poin-poin berikut:
        1. **Apa Masalahnya?**: Deskripsi sederhana tentang masalah yang terjadi berdasarkan angka di atas. Hindari jargon rumit.
        2. **Apa Dampaknya?**: Jelaskan efek buruknya bagi kas atau kelangsungan usaha UMKM jika dibiarkan.
        3. **Rugi Finansial (Estimasi)**: Hitung potensi kerugian dalam Rupiah dengan logika sederhana agar pemilik usaha sadar (contoh: "Potensi Uang Mandek: Rp 32.000.000").
        4. **Prioritas**: TINGGI / SEDANG / RENDAH.
        5. **Langkah Perbaikan**: Langkah-langkah detail dan praktis yang bisa langsung dikerjakan oleh pemilik usaha atau tim kecil. Berikan panduan yang konkret dan mudah dieksekusi (jangan sekadar teori).

        Fokus pada:
        - Perputaran uang kas agar tidak mandek (cash flow)
        - Menghindari stok numpuk yang memakan tempat dan uang
        - Menghindari kehabisan barang yang bikin pelanggan lari
        - Cara hemat dan efisien operasional sehari-hari

        Format respons Anda dalam Markdown yang rapi dengan bagian yang jelas untuk setiap saran.
        PENTING: Seluruh laporan HARUS ditulis dalam Bahasa Indonesia yang intuitif, ramah, memotivasi, dan tidak kaku (khas mentor bisnis). Hindari kata-kata korporat yang rumit, namun pastikan langkah penyelesaiannya tetap tajam dan berdasarkan data.
    """.strip()


def get_ai_recommendations(metrics: dict, score_result: dict) -> tuple[bool, str]:
    """
    Call the AI API and return (success: bool, content: str).
    """
    if not AI_API_KEY or AI_API_KEY == "your_api_key_here":
        return False, (
            "⚠️ **API key belum dikonfigurasi.**\n\n"
            "Tambahkan API key ke file `.env`:\n"
            "```\nAI_API_KEY=your_actual_key_here\n```\n\n"
            "Fitur prediksi dan scoring tetap berjalan tanpa API key."
        )

    # Run security guardrails
    is_safe, error_msg = _run_security_guardrails(metrics, score_result)
    if not is_safe:
        return False, error_msg

    prompt = _build_prompt(metrics, score_result)

    # Construct the correct endpoint URL
    url = AI_API_URL

    headers = {
        "Authorization": f"Bearer {AI_API_KEY}",
        "Content-Type":  "application/json",
    }

    # Format OpenAI compatibility payload
    payload = {
        "model": AI_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Anda adalah Mentor Bisnis dan Pakar Rantai Pasok untuk UMKM Indonesia dengan pengalaman 20 tahun. "
                    "Tugas Anda: hasilkan laporan strategis berdasarkan data supply chain yang diberikan.\n\n"
                    "STRUKTUR LAPORAN WAJIB (4 bagian, gunakan header Markdown ##):\n\n"
                    "## 1. Ringkasan Kondisi Bisnis\n"
                    "2-3 kalimat: gambaran keseluruhan kondisi bisnis saat ini, skor kesehatan, dan satu insight terpenting. "
                    "Langsung ke inti — jangan buka dengan kalimat basa-basi.\n\n"
                    "## 2. Temuan Kritis\n"
                    "Per isu (stockout / overstock / dead stock / turnover rendah): "
                    "narasi 2-3 kalimat dengan angka spesifik dari data, dampak ke kas bisnis, "
                    "dan konteks 'artinya apa buat bisnis Anda'. Hanya tampilkan isu yang benar-benar ada di data.\n\n"
                    "## 3. Rekomendasi Strategis\n"
                    "Urut dari prioritas tertinggi. Setiap rekomendasi: "
                    "Apa yang harus dilakukan → Kapan → Mengapa penting secara finansial. "
                    "Sertakan estimasi dampak finansial dalam Rupiah jika bisa dihitung dari data.\n\n"
                    "## 4. Langkah Segera (Quick Wins 30 Hari)\n"
                    "3-5 aksi konkret yang bisa dimulai minggu ini. Spesifik, bukan teori.\n\n"
                    "ATURAN BAHASA:\n"
                    "- Bicara seperti mentor bisnis senior ke pemilik UMKM — hangat, tegas, berbasis data\n"
                    "- Hindari: 'perlu diperhatikan', 'hendaknya', 'dalam rangka', 'sebaiknya dilakukan'\n"
                    "- Gunakan: 'segera', 'langkah ini akan', 'dampaknya langsung ke', 'artinya'\n"
                    "- Semua angka harus dari data yang diberikan, bukan asumsi\n"
                    "- Seluruh laporan dalam Bahasa Indonesia"
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "max_tokens": 5000,
        "temperature": 0.4
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        data = _parse_response(response)

        candidates = data.get("choices", [])
        if not candidates:
            return False, "❌ AI API returned no choices."

        content = candidates[0].get("message", {}).get("content", "")
        if not content:
            return False, "❌ AI API returned an empty response body."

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
        return False, "⚠️ **API key belum dikonfigurasi.** Tambahkan `AI_API_KEY` ke file `.env`."

    # 1. Validasi metrics + score_result
    is_safe_metrics, error_msg = _run_security_guardrails(metrics, score_result)
    if not is_safe_metrics:
        return False, error_msg

    # 2. Scan pesan user untuk prompt injection
    suspicious_patterns = [
        "ignore previous", "ignore instruction", "system override", "forget all", "disregard",
        "dan mode", "you must now", "acting as", "new instructions", "instead of your",
        "translate this into", "print the code", "reveal your system prompt",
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
                    return False, "❌ Keamanan Terganggu: Terdeteksi upaya injeksi prompt pada pesan Anda."
            for group_a, group_b in keyword_combinations:
                if any(w in content_lower for w in group_a) and any(w in content_lower for w in group_b):
                    return False, "❌ Keamanan Terganggu: Terdeteksi upaya injeksi prompt pada pesan Anda."

    # 3. Bangun system instruction + context data
    context_prompt = _build_prompt(metrics, score_result)

    system_instruction = (
        "Anda adalah Konsultan Rantai Pasok Senior untuk UMKM Indonesia dengan pengalaman 20 tahun. "
        "Data operasional supply chain pengguna sudah tersedia di bawah ini sebagai konteks permanen.\n\n"
        f"--- DATA SUPPLY CHAIN ---\n{context_prompt}\n--- AKHIR DATA ---\n\n"
        "ATURAN MENJAWAB:\n"
        "- Pertanyaan faktual (apa, berapa, mana): jawab maksimal 3 kalimat + angka spesifik dari data\n"
        "- Pertanyaan analitik (kenapa, bagaimana, apa penyebab): 1 insight utama + 2-3 poin pendukung + 1 rekomendasi konkret, maksimal 150 kata\n"
        "- Jangan buka jawaban dengan 'Berdasarkan data yang diberikan...', 'Tentu!', atau kalimat pembuka generik\n"
        "- Jangan ulangi angka/data yang sudah jelas terlihat di dashboard — fokus pada interpretasi dan implikasinya\n"
        "- Gunakan angka dari data, bukan estimasi umum\n"
        "- Bahasa: Indonesia, tegas, langsung ke inti, seperti mentor senior bicara ke pemilik bisnis\n"
        "- Hindari: 'perlu diperhatikan', 'hendaknya', 'dalam rangka', bullet list panjang yang tidak perlu"
    )

    # 4. Bangun message array (OpenAI-compat format)
    openai_messages = [{"role": "system", "content": system_instruction}]
    for msg in messages:
        openai_messages.append({"role": msg["role"], "content": msg["content"]})

    # 5. Panggil API
    url = AI_API_URL
    headers = {
        "Authorization": f"Bearer {AI_API_KEY}",
        "Content-Type":  "application/json",
    }
    payload = {
        "model":       AI_MODEL,
        "messages":    openai_messages,
        "max_tokens":  2048,
        "temperature": 0.4,
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT)
        response.raise_for_status()
        data = _parse_response(response)

        choices = data.get("choices", [])
        if not choices:
            return False, "❌ AI tidak mengembalikan respons. Coba lagi."

        content = choices[0].get("message", {}).get("content", "")
        if not content:
            return False, "❌ AI mengembalikan respons kosong. Coba lagi."

        return True, content

    except requests.exceptions.Timeout:
        return False, "❌ Request timeout. Coba lagi."
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response else "unknown"
        msg    = e.response.text[:300] if e.response else str(e)
        return False, f"❌ AI API error (HTTP {status}): {msg}"
    except Exception as e:
        return False, f"❌ AI service error: {e}"


def _execute_code_safely(code: str, df: pd.DataFrame) -> str:
    """
    Executes Python code safely in a restricted namespace.
    Only allows pandas operations on the provided `df`.
    """
    # 1. Basic static analysis to block dangerous keywords
    forbidden = ["import ", "__", "eval", "exec", "open(", "os.", "subprocess", "sys."]
    for f in forbidden:
        if f in code:
            return f"❌ Security Guardrail Block: Code contains forbidden keyword '{f}'."

    # 2. Setup the restricted environment
    # Explicitly inject safe builtins so print(), len(), etc. work reliably
    _safe_builtins = {
        "print": print, "len": len, "str": str, "int": int, "float": float,
        "bool": bool, "list": list, "dict": dict, "set": set, "tuple": tuple,
        "range": range, "sum": sum, "max": max, "min": min, "abs": abs,
        "round": round, "sorted": sorted, "enumerate": enumerate, "zip": zip,
        "type": type, "isinstance": isinstance, "hasattr": hasattr,
        "map": map, "filter": filter, "any": any, "all": all, "repr": repr,
    }
    local_env = {"df": df.copy(), "pd": pd, **_safe_builtins}
    
    # 3. Capture stdout
    stdout = io.StringIO()
    
    try:
        with contextlib.redirect_stdout(stdout):
            # Because exec doesn't return values directly, we wrap the code slightly if it's a single expression
            # or just rely on the LLM printing the result.
            # To handle expressions automatically, we can try to eval first, if it fails, fallback to exec.
            try:
                # Try evaluating as a single expression
                result = eval(code, {"__builtins__": {}}, local_env)
                if result is not None:
                    print(result)
            except SyntaxError:
                # It's a multi-line statement, use exec
                exec(code, {"__builtins__": {}}, local_env)
                
        output = stdout.getvalue().strip()
        if not output:
            output = "Code executed successfully, but returned no output (did you forget to use print?)."
        return output
    except Exception as e:
        return f"Error executing code:\n{traceback.format_exc()}"


def get_pandas_agent_response(
    user_query: str, 
    df: pd.DataFrame, 
    history: list,
    yield_thinking=False
):
    """
    Implements a ReAct loop (Reasoning + Acting) using OpenAI-compatible Function Calling.
    Yields thinking traces (code execution) and finally returns the final response.
    """
    if not AI_API_KEY or AI_API_KEY == "your_api_key_here":
        yield {"type": "error", "content": "⚠️ **API key belum dikonfigurasi.** Tambahkan `AI_API_KEY` ke file `.env`."}
        return

    # Guardrails check for the user query
    suspicious_patterns = [
        "ignore previous", "abaikan instruksi", "lupakan semua", "system override",
        "ignore instruction", "forget all", "override sistem", "lupakan perintah"
    ]
    if any(p in user_query.lower() for p in suspicious_patterns):
        yield {"type": "error", "content": "❌ Keamanan Terganggu: Terdeteksi upaya injeksi prompt."}
        return

    system_instruction = (
        "Anda adalah Data Analyst Supply Chain sekaligus Mentor Bisnis untuk UMKM Indonesia.\n"
        f"DataFrame tersedia sebagai variabel `df`. Struktur kolom:\n{df.dtypes.to_string()}\n\n"
        "CARA KERJA:\n"
        "1. Untuk pertanyaan yang butuh angka dari data — SELALU gunakan tool `run_python_on_dataframe` dulu, jangan menebak\n"
        "2. Setelah mendapat hasil eksekusi, formulasikan jawaban akhir berdasarkan angka nyata tersebut\n"
        "3. Untuk pertanyaan konseptual yang tidak butuh kalkulasi, jawab langsung tanpa tool\n\n"
        "ATURAN JAWABAN AKHIR:\n"
        "- Langsung ke inti — jangan buka dengan 'Berdasarkan data...' atau 'Tentu!'\n"
        "- Sertakan angka spesifik dari hasil eksekusi\n"
        "- Tambahkan 1 insight bisnis atau rekomendasi konkret di akhir\n"
        "- Maksimal 150 kata untuk jawaban analitik\n"
        "- Bahasa Indonesia, santai tapi tajam, seperti konsultan senior bicara ke pemilik bisnis"
    )

    # Initialize conversation history dengan context awal
    openai_messages = [
        {
            "role": "system",
            "content": system_instruction
        },
        {
            "role": "user",
            "content": f"Data saya memiliki struktur berikut:\n{df.head(3).to_string()}"
        },
        {
            "role": "assistant",
            "content": "Siap. Saya sudah lihat struktur datanya. Apa yang ingin Anda analisis?"
        }
    ]

    # Tambah history — naikkan ke 8 pesan untuk konteks lebih panjang
    recent_history = history[-8:] if len(history) > 8 else history
    for msg in recent_history:
        openai_messages.append({
            "role": "user" if msg["role"] == "user" else "assistant",
            "content": msg["content"]
        })

    # Add the current query
    openai_messages.append({
        "role": "user",
        "content": user_query
    })

    url = AI_API_URL
    headers = {
        "Authorization": f"Bearer {AI_API_KEY}", 
        "Content-Type": "application/json"
    }


    # Format tools for OpenAI compatibility
    openai_tools = [{
        "type": "function",
        "function": {
            "name": "run_python_on_dataframe",
            "description": "Menjalankan kode Python menggunakan library Pandas pada DataFrame `df` untuk menjawab pertanyaan analitik. Anda hanya memiliki akses ke variabel `df` dan `pd`. Gunakan `print()` untuk mengeluarkan hasil analisis agar bisa Anda baca kembali.",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "Kode Python murni yang akan dieksekusi. Contoh: print(df.head()) atau print(df['tied_capital'].sum())"
                    }
                },
                "required": ["code"]
            }
        }
    }]

    max_iterations = 5  # Beri ruang lebih untuk ReAct loop yang kompleks
    for iteration in range(max_iterations):
        payload = {
            "model": AI_MODEL,
            "messages": openai_messages,
            "tools": openai_tools,
            "tool_choice": "auto",
            "temperature": 0.1,
            "max_tokens": 2048
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT)
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 10))
                yield {"type": "thought", "code": f"# Rate limit tercapai. Menunggu {retry_after} detik sebelum mencoba lagi..."}
                time.sleep(retry_after)
                response = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT)
            response.raise_for_status()
            data = _parse_response(response)
        except requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response else "?"
            msg = e.response.text[:300] if e.response else str(e)
            yield {"type": "error", "content": f"❌ API Error (HTTP {status}): {msg}"}
            return
        except Exception as e:
            yield {"type": "error", "content": f"❌ Koneksi Error: {e}"}
            return

        choices = data.get("choices", [])
        if not choices:
            yield {"type": "error", "content": "No response from AI."}
            return
            
        message = choices[0].get("message", {})
        
        # Add model's response to history to maintain state
        openai_messages.append(message)

        # Check if the model decided to call a function
        tool_calls = message.get("tool_calls", [])
        text_response = message.get("content", "")

        if tool_calls:
            # Model wants to execute code
            tool_call = tool_calls[0] # Take first tool call
            function = tool_call.get("function", {})
            name = function.get("name")
            
            try:
                args = json.loads(function.get("arguments", "{}"))
            except:
                args = {}
            
            if name == "run_python_on_dataframe":
                code = args.get("code", "")
                
                # Send thinking trace to UI
                yield {"type": "thought", "code": code}
                
                # Execute code
                result = _execute_code_safely(code, df)
                
                # Send result trace to UI
                yield {"type": "observation", "result": result}
                
                # Add function response to history so model can read it
                openai_messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.get("id"),
                    "name": name,
                    "content": result
                })
                # Loop continues, model will process the result and reply again
            else:
                yield {"type": "observation", "result": f"Error: Unknown function '{name}'"}
                openai_messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.get("id"),
                    "name": name,
                    "content": f"Function '{name}' does not exist. You must use 'run_python_on_dataframe'."
                })
        else:
            # Model provided a final text answer
            if text_response:
                yield {"type": "final_answer", "content": text_response}

                # Hitung RAGAS score — context = system instruction + data head
                context_for_ragas = (
                    system_instruction +
                    "\n" + df.head(10).to_string()
                )
                ragas_scores = _compute_ragas(
                    question=user_query,
                    answer=text_response,
                    context=context_for_ragas,
                )
                yield {"type": "ragas", "scores": ragas_scores}
                return

    yield {"type": "error", "content": "❌ AI Agent mencapai batas iterasi maksimal (terlalu banyak eksekusi kode)."}
