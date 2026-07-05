# 📦 Supply Chain Intelligence Platform
## Dokumentasi Lengkap V2 — Bahasa Indonesia

> **Catatan:** Ini adalah dokumentasi versi terbaru (V2.0.0). File ini **tidak menghapus** `DOKUMENTASI.md` (V1) yang tetap tersimpan sebagai arsip. Versi ini mencakup pembaruan arsitektur ReAct Agent, integrasi Claude AI via OpenAI-compatible API, sistem chat yang disatukan, dan penjabaran peran setiap komponen per halaman.

---

## Daftar Isi

1. [Gambaran Umum](#1-gambaran-umum)
2. [Teknologi yang Digunakan](#2-teknologi-yang-digunakan)
3. [Struktur Proyek](#3-struktur-proyek)
4. [Cara Instalasi](#4-cara-instalasi)
5. [Konfigurasi API AI](#5-konfigurasi-api-ai)
6. [Cara Menjalankan Aplikasi](#6-cara-menjalankan-aplikasi)
7. [Format Data Excel](#7-format-data-excel)
8. [Penjelasan Fitur Aplikasi & Roles per Halaman](#8-penjelasan-fitur-aplikasi--roles-per-halaman)
9. [Penjelasan Setiap File](#9-penjelasan-setiap-file)
10. [Logika Prediksi & Scoring](#10-logika-prediksi--scoring)
11. [Integrasi AI Cloud — Arsitektur Terbaru](#11-integrasi-ai-cloud--arsitektur-terbaru)
12. [ReAct Agent — Cara Kerja Detail](#12-react-agent--cara-kerja-detail)
13. [Security Guardrails](#13-security-guardrails)
14. [Troubleshooting](#14-troubleshooting)
15. [Pengembangan Lanjutan](#15-pengembangan-lanjutan)
16. [Catatan Versi](#16-catatan-versi)

---

## 1. Gambaran Umum

**Supply Chain Intelligence Platform** adalah aplikasi web berbasis AI yang dirancang untuk membantu pelaku **UMKM (Usaha Mikro, Kecil, dan Menengah)** menganalisis dan mengoptimalkan rantai pasok mereka secara otomatis dan mudah dimengerti.

Aplikasi ini dibangun dalam **satu halaman** (single-page) tanpa navigasi kompleks. Pengguna cukup mengunggah file Excel berisi data supply chain, dan sistem akan secara otomatis:

- Mendeteksi sheet dan kolom dari file Excel menggunakan **fuzzy matching**
- Menjalankan prediksi permintaan (demand forecast) berbasis Machine Learning
- Menghitung risiko kehabisan stok (stockout), kelebihan stok (overstock), dan dead stock
- Menghasilkan **Business Health Score** antara 0–100
- Memberikan **rekomendasi bisnis berbasis aturan** (tanpa AI, instan)
- Menghasilkan **laporan konsultan AI** dengan bahasa ramah UMKM
- Menyediakan **asisten analitik interaktif (ReAct Agent)** yang bisa menjalankan kode Python secara real-time pada data Anda

### Cocok Digunakan Untuk:
- Pemilik UMKM yang ingin memahami kondisi stok dengan cepat
- Manajer Operasional & Pengadaan
- Staf Gudang & Logistik
- Analis Bisnis & Keuangan

---

## 2. Teknologi yang Digunakan

| Library | Versi Minimum | Fungsi |
|---|---|---|
| `streamlit` | 1.32.0 | Framework web UI satu halaman |
| `pandas` | 2.2.0 | Manipulasi data + eksekusi kode ReAct di sandbox |
| `numpy` | 1.26.0 | Komputasi numerik |
| `scikit-learn` | 1.4.0 | Linear Regression untuk demand forecast |
| `plotly` | 5.20.0 | Visualisasi interaktif (gauge, bar, scatter, pie) |
| `openpyxl` | 3.1.2 | Membaca file Excel (.xlsx) |
| `requests` | 2.31.0 | HTTP call ke AI Cloud API (OpenAI-compatible format) |
| `python-dotenv` | 1.0.0 | Membaca konfigurasi dari file `.env` |
| `thefuzz` | 0.22.1 | Fuzzy matching nama kolom Excel |
| `python-Levenshtein` | 0.25.0 | Mempercepat kalkulasi fuzzy matching |

### AI Provider (V2)

| Komponen | Keterangan |
|---|---|
| **API Provider** | OpenAgentic.id — proxy OpenAI-compatible |
| **Model** | `claude-sonnet-4.6` (Claude Sonnet 4.6 by Anthropic) |
| **Format Protokol** | OpenAI Chat Completions format (`POST /chat/completions`) |
| **Authentication** | `Authorization: Bearer <API_KEY>` |

---

## 3. Struktur Proyek

```
Supply Chain Intelligence Platform/
|
+-- app.py                          # File utama — jalankan dengan streamlit run app.py
|
+-- services/                       # Logika bisnis & AI
|   +-- __init__.py
|   +-- prediction_engine.py        # Mesin prediksi (forecast, stockout, overstock, dead stock, lead time)
|   +-- scoring_engine.py           # Kalkulasi Business Health Score (0-100)
|   +-- recommendation_engine.py    # Generator rekomendasi berbasis aturan
|   +-- ai_service.py               # Integrasi AI Cloud API (Claude via OpenAgentic)
|
+-- utils/                          # Utilitas umum
|   +-- __init__.py
|   +-- excel_reader.py             # Pembaca Excel + fuzzy column mapping
|   +-- helpers.py                  # Format angka, warna, safe division, dll
|
+-- assets/                         # Folder untuk aset statis (opsional)
|
+-- .env                            # Konfigurasi API Key (JANGAN di-commit ke Git)
+-- .env.example                    # Template .env untuk referensi
+-- requirements.txt                # Daftar dependensi Python
+-- README.md                       # Dokumentasi singkat (Bahasa Inggris)
+-- DOKUMENTASI.md                  # Dokumentasi V1 (arsip, tidak dihapus)
+-- DOKUMENTASI_V2.md               # Dokumentasi ini (terbaru — V2.0.0)
```

---

## 4. Cara Instalasi

### Prasyarat
- Python 3.11 atau lebih baru
- pip (Python package manager)

### Langkah Instalasi

**1. Clone atau download proyek ini ke komputer Anda.**

**2. Install semua dependensi:**
```bash
pip install -r requirements.txt
```

**3. Salin template konfigurasi:**
```bash
cp .env.example .env
```

**4. Isi API key di `.env` (lihat Seksi 5)**

**5. Verifikasi instalasi (opsional):**
```bash
python -c "import streamlit, pandas, numpy, sklearn, plotly, openpyxl, thefuzz; print('OK')"
```

---

## 5. Konfigurasi API AI

Buka file `.env`, lalu isi dengan konfigurasi berikut:

```env
AI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
AI_API_URL=https://openagentic.id/api/v1/chat/completions
AI_MODEL=claude-sonnet-4.6
```

### Penjelasan Variabel `.env`

| Variabel | Keterangan | Nilai Default (V2) |
|---|---|---|
| `AI_API_KEY` | API Key dari OpenAgentic.id | `sk-...` |
| `AI_API_URL` | Endpoint API (OpenAI-compatible format) | `https://openagentic.id/api/v1/chat/completions` |
| `AI_MODEL` | Nama model yang digunakan | `claude-sonnet-4.6` |

> **Catatan:** Fitur prediksi, scoring, dan rekomendasi berbasis aturan **tetap berfungsi tanpa API key**. Hanya fitur "AI Consultant Report" dan "Konsultasi Interaktif" yang membutuhkan API key.

### Kompatibilitas API (V2)

API sekarang menggunakan **format OpenAI Chat Completions**, sehingga kompatibel dengan berbagai provider model:

| Provider | Endpoint | Contoh Model |
|---|---|---|
| OpenAgentic.id (aktif) | `https://openagentic.id/api/v1/chat/completions` | `claude-sonnet-4.6`, `gpt-4o` |
| OpenAI langsung | `https://api.openai.com/v1/chat/completions` | `gpt-4o`, `gpt-4o-mini` |
| Groq | `https://api.groq.com/openai/v1/chat/completions` | `llama-3.3-70b-versatile` |

---

## 6. Cara Menjalankan Aplikasi

```bash
streamlit run app.py
```

Aplikasi akan otomatis terbuka di browser pada alamat:
```
http://localhost:8501
```

> **Tips Windows:** Jika `streamlit` tidak dikenali, gunakan path Python eksplisit:
> `C:\Users\<nama>\AppData\Local\Programs\Python\Python311\python.exe -m streamlit run app.py`

---

## 7. Format Data Excel

### Ketentuan Umum
- Format file: `.xlsx` (Excel 2007 ke atas)
- Sheet akan **terdeteksi otomatis** — jika ada lebih dari satu sheet, akan muncul dropdown
- Nama kolom **tidak harus persis sama** — sistem menggunakan fuzzy matching (minimal 70% kecocokan)

### Kolom yang Didukung

| Kolom Kanonik | Nama Kolom yang Dikenali |
|---|---|
| `product` | Product, Product Name, Nama Produk, Item, Item Name, Goods |
| `sku` | SKU, Item Code, Kode Produk, Product Code, Article, Part Number |
| `category` | Category, Kategori, Group, Type, Product Type, Segment |
| `warehouse` | Warehouse, Gudang, Location, Lokasi, Depot, Store |
| `date` | Date, Tanggal, Periode, Period, Month, Bulan |
| `sales` | Sales, Penjualan, Qty Sold, Quantity Sold, Units Sold, Sold |
| `stock` | Stock, Stok, Inventory, Inventori, On Hand, Closing Stock |
| `purchase` | Purchase, Pembelian, Receipt, Incoming, Replenishment, Order Qty |
| `lead_time` | Lead Time, Lead_Time, LT, Supplier Lead Time, Procurement Time |
| `cost` | Cost, Harga Pokok, HPP, COGS, Unit Cost, Purchase Price |
| `selling_price` | Selling Price, Harga Jual, Price, Retail Price, Unit Price |
| `supplier` | Supplier, Vendor, Pemasok, Distributor |

### Contoh Format Excel yang Valid

| SKU | Nama Produk | Kategori | Penjualan | Stok | Lead Time | Harga Pokok |
|---|---|---|---|---|---|---|
| SKU-001 | Produk A | Electronics | 150 | 500 | 7 | 75000 |
| SKU-002 | Produk B | Food | 320 | 200 | 3 | 12000 |
| SKU-003 | Produk C | Apparel | 0 | 800 | 14 | 45000 |

### Catatan Penting
- Kolom yang tidak ditemukan **tidak akan menyebabkan crash** — hanya sebagian analisis yang tidak tampil
- Data numerik dengan format teks (misalnya "1.500") akan dikonversi otomatis
- Baris dan kolom yang sepenuhnya kosong diabaikan

---

## 8. Penjelasan Fitur Aplikasi & Roles per Halaman

Aplikasi terdiri dari **5 seksi** yang tampil dalam satu halaman dari atas ke bawah.

---

### Seksi 1 — Upload Excel Data

**Fungsi:** Mengunggah file Excel sebagai sumber data utama aplikasi.

**Roles di Seksi ini:**

| Komponen | Peran |
|---|---|
| `app.py` | Merender widget upload, expander mapping, preview data |
| `utils/excel_reader.py` — `read_excel()` | Membaca semua sheet dari file yang di-upload |
| `utils/excel_reader.py` — `auto_select_sheet()` | Jika >1 sheet, tampilkan dropdown pilihan |
| `utils/excel_reader.py` — `map_columns()` | Fuzzy matching nama kolom ke nama kanonik |

**Alur:**
```
User upload .xlsx
    |
    v
excel_reader.read_excel()  ->  dict {sheet_name: DataFrame}
    |
    v
excel_reader.auto_select_sheet()  ->  (sheet_name, raw_df)
    |
    v
excel_reader.map_columns(raw_df)  ->  (mapped_df, col_mapping, missing_cols)
    |
    v
Tampilkan: sukses/gagal, mapping detail, preview 5 baris
```

**Output yang ditampilkan:**
- Status baris × kolom yang berhasil dibaca
- Tabel mapping kolom (nama asli → nama kanonik)
- Peringatan jika ada kolom yang tidak ditemukan
- Preview 5 baris pertama data

---

### Seksi 2 — AI Analysis — Prediction Summary

**Fungsi:** Menampilkan ringkasan hasil analisis prediktif secara otomatis tanpa perlu API key.

**Roles di Seksi ini:**

| Komponen | Peran |
|---|---|
| `app.py` | Merender 5 KPI card dan 5 tab visualisasi |
| `services/prediction_engine.py` — `build_summary()` | Menjalankan semua analitik dan mengembalikan dict metrik |
| `services/prediction_engine.py` — `forecast_demand()` | Prediksi permintaan periode berikutnya per SKU |
| `services/prediction_engine.py` — `stockout_risk()` | Klasifikasi risiko kehabisan stok per SKU |
| `services/prediction_engine.py` — `overstock_analysis()` | Identifikasi SKU kelebihan stok dan modal tertahan |
| `services/prediction_engine.py` — `dead_stock_analysis()` | Identifikasi SKU yang tidak bergerak |
| `services/prediction_engine.py` — `lead_time_analysis()` | Analisis kecukupan stok vs lead time supplier |

**5 KPI Card:**

| Card | Keterangan | Warna Indikator |
|---|---|---|
| Total SKUs | Jumlah SKU unik yang dianalisis | Biru (netral) |
| High Stockout Risk | SKU berisiko kehabisan stok TINGGI | Merah jika > 0, Hijau jika 0 |
| Overstocked | SKU dengan kelebihan stok | Kuning jika > 0, Hijau jika 0 |
| Dead Stock | SKU penjualan nol/sangat rendah | Kuning jika > 0, Hijau jika 0 |
| Capital Tied (Overstock) | Modal tertahan di stok berlebih | Ungu |

**5 Tab Detail:**

| Tab | Visualisasi | Isi Tabel |
|---|---|---|
| Demand Forecast | Bar chart per SKU, warna per metode | SKU, forecast_demand, method |
| Stockout Risk | Scatter plot Days of Inventory vs Daily Sales | SKU, stockout_risk, days_of_inventory, lead_time_days |
| Overstock | Bar chart excess_qty per SKU | SKU, avg_stock, daily_sales, ideal_stock, excess_qty, tied_capital |
| Dead Stock | Pie chart aktif vs dead | SKU, total_sales, periods, zero_periods, dead_stock |
| Lead Time | Grouped bar: Lead Time vs Days of Inventory | SKU, avg_lead_time, days_of_inventory, delay_risk |

---

### Seksi 3 — Business Health Score

**Fungsi:** Menampilkan skor kesehatan bisnis supply chain secara holistik dalam skala 0–100.

**Roles di Seksi ini:**

| Komponen | Peran |
|---|---|
| `app.py` — `render_gauge()` | Membuat Plotly gauge chart (speedometer) |
| `app.py` — `render_component_bar()` | Membuat horizontal bar chart breakdown komponen |
| `services/scoring_engine.py` — `calculate_score()` | Menghitung skor dari 5 komponen berbobot |
| `services/scoring_engine.py` — `_label()` | Konversi skor ke label teks + warna hex |
| `services/scoring_engine.py` — `_explain()` | Hasilkan bullet poin penjelasan kondisi |

**Label Skor:**

| Skor | Label | Warna |
|---|---|---|
| 80–100 | Excellent | Hijau |
| 60–79 | Good | Biru |
| 40–59 | Warning | Kuning |
| 0–39 | Critical | Merah |

---

### Seksi 4 — Recommendations

**Fungsi:** Tabel rekomendasi terstruktur berbasis aturan — **instan, tanpa API key**.

**Roles di Seksi ini:**

| Komponen | Peran |
|---|---|
| `app.py` | Merender tabel dengan color-coded priority |
| `services/recommendation_engine.py` — `generate_recommendations()` | Evaluasi kondisi metrik dan buat baris rekomendasi |

**Kolom tabel:**

| Kolom | Keterangan |
|---|---|
| Priority | Merah HIGH / Kuning MEDIUM / Hijau LOW |
| Problem | Masalah spesifik yang terdeteksi dari data |
| Financial Impact | Estimasi dampak finansial dalam Rupiah |
| Business Impact | Dampak operasional jika tidak ditangani |
| Suggested Action | Tindakan konkret yang disarankan |

**Kondisi trigger rekomendasi:**

```
high_stockout > 0      ->  HIGH:   Naikkan PO segera
medium_stockout > 0    ->  MEDIUM: Review reorder point
overstock_count > 0    ->  MEDIUM: Tunda pembelian, clearance
dead_stock_count > 0   ->  MEDIUM: Program clearance / write-off
demand_cv > 1.0        ->  MEDIUM: Pisahkan SKU erratic dari regular
inventory_turnover < 4 ->  LOW:    Review level Min/Max inventaris
Tidak ada masalah      ->  LOW:    Lanjutkan monitoring rutin
```

---

### Seksi 5 — AI Advisor & Chatbot

**Fungsi:** Menyediakan dua mode interaksi berbasis AI Claude Sonnet 4.6 dalam satu antarmuka tab.

**Roles di Seksi ini (global):**

| Komponen | Peran |
|---|---|
| `app.py` | Merender dua tab, status box analisis, riwayat chat, tombol hapus |
| `services/ai_service.py` | Semua logika AI: prompt building, API call, ReAct loop, guardrails, sandbox |

---

#### Tab 1 — Laporan Strategis

**Fungsi:** Menghasilkan laporan mendalam 4-bagian dari AI.

**Roles:**

| Komponen | Peran |
|---|---|
| `ai_service._run_security_guardrails()` | Validasi data sebelum dikirim ke AI |
| `ai_service._build_prompt()` | Susun prompt dari ringkasan metrik + tabel per SKU |
| `ai_service._format_*_table()` | Serialisasi DataFrame detail ke teks tabel |
| `ai_service.get_ai_recommendations()` | Satu request ke API, kembalikan (bool, str) |

**Alur:**
```
Klik "Generate AI Consultant Report"
    |
    v
_run_security_guardrails(metrics, score_result)  ->  pass/fail
    |
    v
_build_prompt(metrics, score_result)
    |  termasuk tabel per SKU dari:
    |    _format_stockout_table()
    |    _format_overstock_table()
    |    _format_dead_stock_table()
    |    _format_forecast_table()
    v
POST /chat/completions  {model, messages, max_tokens=5000, temperature=0.4}
    |
    v
_parse_response()  ->  strip SSE trailer jika ada
    |
    v
Tampilkan laporan Markdown di UI
```

**Persona AI:** Mentor Bisnis & Pakar Rantai Pasok untuk UMKM Indonesia (20 tahun pengalaman)

**Struktur Laporan (4 bagian wajib):**
```
## 1. Ringkasan Kondisi Bisnis
## 2. Temuan Kritis
## 3. Rekomendasi Strategis
## 4. Langkah Segera (Quick Wins 30 Hari)
```

---

#### Tab 2 — Konsultasi Interaktif (ReAct Agent)

**Fungsi:** Chat interaktif dimana AI secara **otomatis menjalankan kode Python** pada dataset jika diperlukan.

**Roles:**

| Komponen | Peran |
|---|---|
| `ai_service.get_pandas_agent_response()` | Generator ReAct loop — yield trace per iterasi |
| `ai_service._execute_code_safely()` | Sandbox eksekusi kode Python |
| `app.py` | Merender status box, menyembunyikan kode raw, tampilkan jawaban final |

**Alur ReAct Loop:**
```
User mengetik pertanyaan
    |
    v
Guardrails scan (pola injeksi prompt)
    |
    v
Susun openai_messages (system + history + query)
    |
    v
+-- LOOP (maks 5 iterasi) --+
|                            |
|  POST /chat/completions    |
|       |                    |
|       v                    |
|  tool_calls ada?           |
|  |                         |
|  | YA:                     |
|  |   run_python_on_dataframe(code)
|  |       |                 |
|  |       v                 |
|  |   _execute_code_safely(code, df)
|  |       |                 |
|  |       +-> cek keyword  |
|  |       +-> sandbox exec |
|  |       +-> tangkap output
|  |       |                 |
|  |   yield {thought, code} |  <- UI: "Mengekstrak data..."
|  |   yield {observation}   |  <- tersembunyi dari UI
|  |   tambah tool_result ke messages
|  |   lanjut iterasi        |
|  |                         |
|  | TIDAK:                  |
|  |   yield {final_answer}  |  <- UI: tampilkan jawaban
|  |   return                |
|  |                         |
+----------------------------+
    |
    v
Simpan ke session_state.chat_messages
```

**Penggunaan UI ReAct:**
- Kode Python yang dijalankan AI **disembunyikan** dari pengguna
- Hanya status "💻 Mengekstrak dan memproses data..." yang ditampilkan
- Jawaban akhir langsung muncul di UI setelah iterasi selesai

---

## 9. Penjelasan Setiap File

---

### `app.py` — File Utama

File entry point Streamlit. Mengatur seluruh alur UI dari atas ke bawah.

**Fungsi-fungsi internal:**

| Fungsi | Keterangan |
|---|---|
| `metric_card(label, value, sub, border_color)` | HTML kartu KPI dengan warna border dinamis |
| `risk_badge(risk)` | HTML badge berwarna untuk level risiko |
| `render_gauge(score, label, color)` | Plotly gauge chart untuk Business Health Score |
| `render_component_bar(components)` | Horizontal bar chart untuk breakdown skor |
| `highlight_risk(val)` | Fungsi styling pandas untuk warna baris tabel |

**Alur eksekusi lengkap (V2):**
```
Upload File (.xlsx)
    |
    v
excel_reader: read_excel() -> auto_select_sheet() -> map_columns()
    |
    v
prediction_engine: build_summary(mapped_df) -> metrics dict
    |
    v
scoring_engine: calculate_score(metrics) -> score_result dict
    |
    v
recommendation_engine: generate_recommendations(metrics, score_result) -> rec_df
    |
    v
Render Seksi 1, 2, 3, 4 ke halaman
    |
    v  (opsional, interaktif oleh user)
Seksi 5 — AI Advisor & Chatbot:
    |
    +-- Tab "Laporan Strategis":
    |       ai_service.get_ai_recommendations()
    |       [single request, non-streaming]
    |
    +-- Tab "Konsultasi Interaktif":
            ai_service.get_pandas_agent_response()
            [ReAct loop, streaming via Python generator]
```

---

### `services/prediction_engine.py`

Berisi semua logika analitik supply chain. Tidak bergantung pada AI — murni Python/Pandas.

**Fungsi utama:**

| Fungsi | Input | Output |
|---|---|---|
| `prepare(df)` | DataFrame mentah | DataFrame bersih dengan tipe data tepat |
| `forecast_demand(df)` | DataFrame | DataFrame: SKU, forecast_demand, method |
| `stockout_risk(df)` | DataFrame | DataFrame: SKU, daily_sales, days_of_inventory, stockout_risk |
| `overstock_analysis(df)` | DataFrame | DataFrame: SKU, excess_qty, tied_capital, overstock (bool) |
| `dead_stock_analysis(df)` | DataFrame | DataFrame: SKU, total_sales, zero_periods, dead_stock (bool) |
| `lead_time_analysis(df)` | DataFrame | DataFrame: SKU, avg_lead_time, days_of_inventory, delay_risk |
| `build_summary(df)` | DataFrame | Dict berisi semua metrik + DataFrame detail (key prefixed `_`) |

**Konstanta:**
- `OVERSTOCK_DAYS = 60` — stok > 60 hari penjualan = overstock
- `DEFAULT_LEAD_TIME = 7` — digunakan jika kolom lead_time tidak ada
- Dead stock threshold: >=80% periode dengan penjualan = 0

---

### `services/scoring_engine.py`

Menghitung Business Health Score 0–100 dari 5 komponen berbobot.

**Bobot Komponen:**

| Komponen | Bobot | Formula |
|---|---|---|
| Demand Stability | 25% | max(0, min(100, (1 - CV/2) x 100)) |
| Inventory Turnover | 25% | min(100, (turnover/12) x 100) |
| Stockout Risk | 20% | max(0, (1 - penalty) x 100) |
| Overstock Control | 15% | max(0, (1 - overstock_count/total) x 100) |
| Dead Stock Control | 15% | max(0, (1 - dead_count/total) x 100) |

---

### `services/recommendation_engine.py`

Menghasilkan rekomendasi terstruktur berbasis aturan **tanpa AI**.

**Estimasi finansial per kondisi:**
- SKU HIGH stockout → Rp 50.000.000 potensi lost sales per SKU
- SKU MEDIUM stockout → Rp 25.000.000 risiko per SKU
- Overstock → menggunakan `tied_capital` aktual dari prediction engine
- Dead stock → Rp 15.000.000 estimasi write-off per SKU

---

### `services/ai_service.py` — Layanan AI (V2)

Semua komunikasi dengan AI Cloud API menggunakan format OpenAI-compatible.

**Fungsi-fungsi:**

| Fungsi | Keterangan |
|---|---|
| `_parse_response(response)` | Parse JSON — strip SSE trailer `data: [DONE]` jika ada |
| `_run_security_guardrails(metrics, score_result)` | Scan metrik untuk injeksi prompt |
| `_format_stockout_table(metrics)` | Serialisasi DataFrame stockout ke teks |
| `_format_overstock_table(metrics)` | Serialisasi DataFrame overstock ke teks |
| `_format_dead_stock_table(metrics)` | Serialisasi DataFrame dead stock ke teks |
| `_format_forecast_table(metrics)` | Serialisasi DataFrame forecast ke teks |
| `_build_prompt(metrics, score_result)` | Susun prompt lengkap (ringkasan + tabel per SKU) |
| `_execute_code_safely(code, df)` | Eksekusi kode dalam sandbox, kembalikan output |
| `get_ai_recommendations(metrics, score_result)` | Laporan Strategis — kembalikan (bool, str) |
| `get_ai_chat_response(messages, metrics, score_result)` | Chat biasa dengan konteks metrik |
| `get_pandas_agent_response(user_query, df, history)` | ReAct Agent — generator yield traces |

**Parameter konfigurasi API (V2):**

| Parameter | Laporan Strategis | ReAct Agent |
|---|---|---|
| `temperature` | 0.4 | 0.1 |
| `max_tokens` | 5000 | 2048 per iterasi |
| `max_iterations` | 1 (single call) | 5 (maks loop) |
| `history_limit` | Semua messages | 8 pesan terakhir |

---

### `utils/excel_reader.py`

| Fungsi | Keterangan |
|---|---|
| `read_excel(uploaded_file)` | Baca semua sheet, hapus baris/kolom kosong |
| `auto_select_sheet(sheets)` | Jika 1 sheet → return langsung; >1 → selectbox |
| `map_columns(df)` | Fuzzy matching kolom → (mapped_df, mapping, missing) |

Threshold fuzzy matching: **70%** (Levenshtein distance via `thefuzz`)

---

### `utils/helpers.py`

| Fungsi | Keterangan |
|---|---|
| `safe_divide(num, den, fallback)` | Pembagian aman (no ZeroDivisionError) |
| `format_currency(value, prefix)` | Format ke string mata uang Rupiah |
| `format_number(value, decimals)` | Format dengan pemisah ribuan |
| `risk_color(risk)` | HIGH/MEDIUM/LOW -> hex color |
| `score_label(score)` | 0-100 -> label + warna |
| `coerce_numeric(df, cols)` | Paksa kolom ke numerik |
| `coerce_dates(df, col)` | Parse kolom tanggal ke datetime |
| `fillna_defaults(df)` | Isi NaN: string -> "Unknown", numerik -> 0 |

---

## 10. Logika Prediksi & Scoring

### Demand Forecast

```
Jumlah data >= 3 periode  ->  Linear Regression
Jumlah data 1-2 periode   ->  Rolling Average (rata-rata 3 periode terakhir)
Tidak ada data            ->  Forecast = 0 (ditandai "No Data")
```

**Linear Regression:**
- X = indeks waktu ordinal (0, 1, 2, ...)
- Y = nilai penjualan historis
- Prediksi untuk periode N+1
- Nilai negatif diklamping ke 0

---

### Stockout Risk

```
Days of Inventory  =  Rata-rata Stok / Rata-rata Penjualan Harian

Klasifikasi:
  Days of Inventory < Lead Time         ->  HIGH
  Days of Inventory < Lead Time x 2     ->  MEDIUM
  Days of Inventory >= Lead Time x 2    ->  LOW
```

Jika kolom `lead_time` tidak ada: gunakan DEFAULT_LEAD_TIME = 7 hari

---

### Overstock Analysis

```
Ideal Stock  =  Penjualan Harian x 60 hari
Overstock    =  True jika Avg Stok > Ideal Stock
Excess Qty   =  Avg Stok - Ideal Stock  (diklamping ke 0)
Tied Capital =  Excess Qty x Avg Harga Pokok
```

---

### Dead Stock Detection

```
Zero Ratio  =  Jumlah Periode Penjualan Nol / Total Periode
Dead Stock  =  True jika Total Penjualan == 0 ATAU Zero Ratio >= 80%
```

---

### Business Health Score

```
1. Demand Stability Score  =  max(0, min(100, (1 - CV/2) x 100))
   CV = std(penjualan) / mean(penjualan)

2. Turnover Score          =  min(100, (turnover/12) x 100)
   Turnover = total_sales / avg_stock

3. Stockout Score          =  max(0, (1 - penalty) x 100)
   Penalty = (HIGH_count x 2 + MEDIUM_count x 1) / (total_SKU x 2)

4. Overstock Score         =  max(0, (1 - overstock_count/total_SKU) x 100)

5. Dead Stock Score        =  max(0, (1 - dead_count/total_SKU) x 100)

TOTAL = (1 x 0.25) + (2 x 0.25) + (3 x 0.20) + (4 x 0.15) + (5 x 0.15)
```

---

## 11. Integrasi AI Cloud — Arsitektur Terbaru

### Perbandingan V1 vs V2

| Aspek | V1 (Gemini Native) | V2 (OpenAI-Compatible) |
|---|---|---|
| Provider | Google AI Studio | OpenAgentic.id |
| Model | gemini-2.5-flash | claude-sonnet-4.6 |
| Auth Header | x-goog-api-key: KEY | Authorization: Bearer KEY |
| Request Body | contents[].parts[] | messages[{role, content}] |
| Tool Calling | functionDeclarations + functionCall | tools[{type, function}] + tool_calls |
| Response Parse | candidates[].content.parts[] | choices[].message.content |
| SSE Handling | Tidak perlu | _parse_response() strip `data: [DONE]` |

### Data yang Dikirim ke AI

**Laporan Strategis** — dikirim sebagai teks prompt:
- Ringkasan metrik agregat (angka total, skor, CV, turnover, dll.)
- Tabel per-SKU yang di-serialisasi ke teks (stockout, overstock, dead stock, forecast)
- Instruksi format laporan 4 bagian
- **Raw DataFrame TIDAK dikirim ke AI**

**Konsultasi Interaktif (ReAct)** — dikirim:
- System instruction + `df.head(3)` sebagai konteks struktural
- 8 pesan history terakhir
- Pertanyaan user
- Hasil eksekusi kode sebagai `tool` message setelah tiap iterasi

---

## 12. ReAct Agent — Cara Kerja Detail

### Konsep ReAct (Reasoning + Acting)

ReAct menggabungkan tiga siklus berulang:
1. **Reasoning (Berpikir)** — AI merencanakan kode yang perlu dijalankan
2. **Acting (Bertindak)** — AI memanggil tool `run_python_on_dataframe`
3. **Observing (Mengamati)** — AI membaca hasil eksekusi, memutuskan langkah selanjutnya

### Tool yang Tersedia untuk AI

```
Nama:     run_python_on_dataframe
Tipe:     function (OpenAI tools format)
Deskripsi: Menjalankan kode Python menggunakan Pandas pada DataFrame df
           untuk menjawab pertanyaan analitik
Parameter:
  code (string) — kode Python murni yang akan dieksekusi
                  Contoh: print(df.head()) atau print(df['stock'].sum())
Tersedia: df (copy dataset), pd (pandas)
Gunakan print() untuk mengeluarkan output yang bisa dibaca AI
```

### Sandbox Eksekusi Kode

**Yang diizinkan:**
```python
# Variabel
df   # Salinan (copy) dataset — perubahan tidak permanen
pd   # Library pandas

# Fungsi bawaan yang di-whitelist secara eksplisit
print, len, str, int, float, bool, list, dict, set, tuple,
range, sum, max, min, abs, round, sorted, enumerate, zip,
type, isinstance, hasattr, map, filter, any, all, repr
```

**Yang diblokir (keyword forbidden):**
```
import   -> tidak bisa import library baru
__       -> akses dunder/magic diblokir
eval     -> eksekusi kode arbitrer diblokir
exec     -> eksekusi kode arbitrer diblokir
open(    -> tidak bisa buka file
os.      -> tidak bisa akses sistem operasi
subprocess -> tidak bisa jalankan proses baru
sys.     -> tidak bisa akses sys module
```

### Penanganan Error di ReAct Loop

| Kondisi | Penanganan |
|---|---|
| AI memanggil fungsi yang tidak ada | Kirim error sebagai tool response, AI koreksi diri |
| Kode mengandung keyword berbahaya | Sandbox blok dan kembalikan pesan error ke AI |
| SyntaxError pada kode multi-baris | Fallback dari eval ke exec |
| API error 429 (rate limit) | Baca header Retry-After, tampilkan notif, auto-retry |
| Iterasi melebihi batas (5x) | Yield error "batas iterasi maksimal" |

---

## 13. Security Guardrails

### Layer 1 — Validasi Data Metrik

Sebelum data dikirim ke AI untuk laporan strategis, semua nilai dalam `metrics` dan `score_result` dipindai:
- Deteksi pola mencurigakan dalam nilai string (tanda `<`, `>`, `"`, backslash berlebih)
- Cegah data yang bisa membentuk prompt berbahaya ketika dimasukkan ke dalam teks

### Layer 2 — Prompt Injection Guard (Chat)

Setiap pesan user dipindai terhadap pola injeksi sebelum dikirim ke API:

```
Pola kata tunggal yang diblokir:
  "ignore previous", "system override", "forget all",
  "abaikan instruksi", "lupakan semua", "override sistem", ...

Kombinasi kata yang diblokir:
  [ignore/abaikan/lupakan] + [instruction/instruksi/tugas]
  [reveal/bocorkan] + [prompt/system/kode]
  [acting as/bertindak sebagai] + [hacker/dan mode]
```

### Layer 3 — ReAct Guardrails

Query user ke ReAct Agent juga dipindai:
```
"ignore previous", "abaikan instruksi", "lupakan semua",
"system override", "ignore instruction", "forget all",
"override sistem", "lupakan perintah"
```

### Layer 4 — Sandbox Eksekusi Kode

- Keyword berbahaya diblokir sebelum eksekusi (statik analysis)
- `__builtins__` dikosongkan — hanya whitelist eksplisit yang bisa digunakan
- `df` yang dieksekusi adalah `df.copy()` — perubahan tidak mempengaruhi data asli
- stdout di-redirect dan di-capture — output tidak bisa mengakses sistem

---

## 14. Troubleshooting

### Instalasi & Startup

**ModuleNotFoundError: No module named 'thefuzz'**
```bash
pip install thefuzz python-Levenshtein
```

**ModuleNotFoundError: No module named 'streamlit'**
```bash
pip install -r requirements.txt
```

**Port 8501 sudah digunakan**
```bash
streamlit run app.py --server.port 8502
```

### Data Excel

**Semua kolom muncul sebagai "not found"**
- Periksa nama kolom — pastikan tidak ada spasi berlebih di awal/akhir
- Threshold fuzzy matching adalah 70% — nama terlalu berbeda tidak terdeteksi
- Lihat tabel alias di Seksi 7 dan rename kolom Excel Anda

**File Excel tidak terbaca**
- Pastikan format `.xlsx` bukan `.xls` atau `.csv`
- Tutup file Excel terlebih dahulu sebelum upload

### AI Features

**AI Consultant Report error HTTP 401**
- Periksa `AI_API_KEY` di file `.env`
- Pastikan tidak ada spasi tersembunyi di sekitar key
- Restart Streamlit setelah mengubah `.env`

**Error HTTP 429 (Rate Limit)**
- Sistem otomatis retry — tunggu beberapa saat
- Jika terlalu sering: kurangi frekuensi request atau upgrade plan API

**ReAct Agent: jawaban muncul tanpa angka (AI menebak)**
- Coba restart sesi chat (hapus riwayat)
- Pastikan kolom yang Anda sebutkan dalam pertanyaan ada di data

**FutureWarning dari pandas**
- Tidak mempengaruhi fungsi — warning muncul di terminal saja
- Akan diperbaiki di versi berikutnya

---

## 15. Pengembangan Lanjutan

### Fitur yang Bisa Ditambahkan

| Fitur | Estimasi Kesulitan | Keterangan |
|---|---|---|
| Export laporan ke PDF/Excel | Rendah | Gunakan `openpyxl` atau `reportlab` |
| Streaming jawaban AI (typewriter) | Sedang | `stream=True` di API + `st.write_stream` |
| Memory lintas sesi | Sedang | Simpan riwayat ke JSON atau SQLite |
| Filter per warehouse/kategori | Rendah | Tambahkan `st.multiselect` di sidebar |
| Notifikasi email otomatis | Sedang | Gunakan `smtplib` untuk alert |
| Integrasi database | Tinggi | Ganti upload dengan SQLAlchemy |
| Forecast canggih (ARIMA, Prophet) | Tinggi | Tambahkan `statsmodels` atau `prophet` |
| Multi-agent (planning + execution) | Tinggi | LangGraph atau AutoGen |
| Knowledge Base RAG dari tabel | Sedang | Embed tabel ke vector store |

### Cara Mengubah Model AI

Edit file `.env`:
```env
AI_MODEL=claude-sonnet-4.6      # Saat ini aktif (cerdas, premium)
AI_MODEL=claude-haiku-3.5       # Lebih cepat dan murah
AI_MODEL=gpt-4o                 # Jika menggunakan OpenAI langsung
AI_MODEL=gpt-4o-mini            # Versi hemat OpenAI
```

### Cara Mengubah Bobot Scoring

Edit `services/scoring_engine.py`:
```python
WEIGHTS = {
    "demand_stability":   0.25,
    "inventory_turnover": 0.25,
    "stockout_risk":      0.20,
    "overstock":          0.15,
    "dead_stock":         0.15,
    # Total harus = 1.0
}
```

### Cara Menambah Alias Kolom Baru

Edit `utils/excel_reader.py`:
```python
COLUMN_ALIASES = {
    "sales": ["sales", "penjualan", "qty sold", "nama_kolom_baru"],
    ...
}
```

### Cara Mengubah Threshold Overstock

Edit `services/prediction_engine.py`:
```python
OVERSTOCK_DAYS = 60  # Ubah ke 45 atau 90 sesuai kebijakan
```

---

## 16. Catatan Versi

| Versi | Tanggal | Perubahan Utama |
|---|---|---|
| 1.0.0 | 2026-07-04 | Rilis pertama — fitur dasar dengan Gemini AI |
| 2.0.0 | 2026-07-05 | Migrasi ke Claude Sonnet 4.6 via OpenAgentic.id (OpenAI-compatible format); penambahan ReAct Agent dengan sandbox eksekusi kode; penyatuan tab Chat + ReAct menjadi satu tab "Konsultasi Interaktif"; gaya bahasa UMKM; security guardrails 4 lapis; penambahan `_parse_response()` untuk SSE compatibility; dokumentasi V2 ini |

---

*Dokumentasi ini ditulis untuk Supply Chain Intelligence Platform v2.0.0*
*Dibuat dengan Python 3.11 + Streamlit + Claude Sonnet 4.6 (via OpenAgentic.id)*
*File asli V1: DOKUMENTASI.md — tetap tersimpan sebagai arsip*
