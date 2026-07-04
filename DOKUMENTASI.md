# 📦 Supply Chain Intelligence Platform
## Dokumentasi Lengkap — Bahasa Indonesia

---

## Daftar Isi

1. [Gambaran Umum](#1-gambaran-umum)
2. [Teknologi yang Digunakan](#2-teknologi-yang-digunakan)
3. [Struktur Proyek](#3-struktur-proyek)
4. [Cara Instalasi](#4-cara-instalasi)
5. [Konfigurasi API AI](#5-konfigurasi-api-ai)
6. [Cara Menjalankan Aplikasi](#6-cara-menjalankan-aplikasi)
7. [Format Data Excel](#7-format-data-excel)
8. [Penjelasan Fitur Aplikasi](#8-penjelasan-fitur-aplikasi)
9. [Penjelasan Setiap File](#9-penjelasan-setiap-file)
10. [Logika Prediksi & Scoring](#10-logika-prediksi--scoring)
11. [Integrasi AI Cloud](#11-integrasi-ai-cloud)
12. [Troubleshooting](#12-troubleshooting)
13. [Pengembangan Lanjutan](#13-pengembangan-lanjutan)

---

## 1. Gambaran Umum

**Supply Chain Intelligence Platform** adalah aplikasi web berbasis AI yang dirancang untuk membantu bisnis menganalisis dan mengoptimalkan rantai pasok mereka secara otomatis.

Aplikasi ini dibangun dalam **satu halaman** (single-page) tanpa navigasi kompleks. Pengguna cukup mengunggah file Excel berisi data supply chain, dan sistem akan secara otomatis:

- Mendeteksi sheet dan kolom dari file Excel
- Menjalankan prediksi permintaan (demand forecast)
- Menghitung risiko kehabisan stok (stockout), kelebihan stok (overstock), dan dead stock
- Menghasilkan **Business Health Score** antara 0–100
- Memberikan **rekomendasi bisnis berbasis aturan**
- Menghasilkan **laporan konsultan AI** melalui AI Cloud API

### Cocok Digunakan Untuk:
- Manajer Supply Chain & Inventory
- Tim Pengadaan & Logistik
- Analis Bisnis & Keuangan
- Demonstrasi enterprise / presentasi manajemen

---

## 2. Teknologi yang Digunakan

| Library | Versi Minimum | Fungsi |
|---|---|---|
| `streamlit` | 1.32.0 | Framework web UI satu halaman |
| `pandas` | 2.2.0 | Manipulasi dan analisis data |
| `numpy` | 1.26.0 | Komputasi numerik |
| `scikit-learn` | 1.4.0 | Linear Regression untuk demand forecast |
| `plotly` | 5.20.0 | Visualisasi interaktif (gauge, bar, scatter, pie) |
| `openpyxl` | 3.1.2 | Membaca file Excel (.xlsx) |
| `requests` | 2.31.0 | HTTP call ke AI Cloud API |
| `python-dotenv` | 1.0.0 | Membaca konfigurasi dari file `.env` |
| `thefuzz` | 0.22.1 | Fuzzy matching nama kolom Excel |
| `python-Levenshtein` | 0.25.0 | Mempercepat kalkulasi fuzzy matching |

---

## 3. Struktur Proyek

```
Supply Chain Intelligence Platform/
│
├── app.py                          # File utama — jalankan dengan streamlit run app.py
│
├── services/                       # Logika bisnis & AI
│   ├── __init__.py
│   ├── prediction_engine.py        # Mesin prediksi (forecast, stockout, overstock, dead stock, lead time)
│   ├── scoring_engine.py           # Kalkulasi Business Health Score (0–100)
│   ├── recommendation_engine.py    # Generator rekomendasi berbasis aturan
│   └── ai_service.py               # Integrasi AI Cloud API
│
├── utils/                          # Utilitas umum
│   ├── __init__.py
│   ├── excel_reader.py             # Pembaca Excel + fuzzy column mapping
│   └── helpers.py                  # Format angka, warna, safe division, dll
│
├── assets/                         # Folder untuk aset statis (opsional)
│
├── .env                            # Konfigurasi API Key (JANGAN di-commit ke Git)
├── requirements.txt                # Daftar dependensi Python
├── README.md                       # Dokumentasi singkat (Bahasa Inggris)
└── DOKUMENTASI.md                  # Dokumentasi lengkap ini (Bahasa Indonesia)
```

---

## 4. Cara Instalasi

### Prasyarat
- Python 3.12 atau lebih baru
- pip (Python package manager)

### Langkah Instalasi

**1. Clone atau download proyek ini ke komputer Anda.**

**2. Install semua dependensi:**
```bash
pip install -r requirements.txt
```

**3. Verifikasi instalasi (opsional):**
```bash
python -c "import streamlit, pandas, numpy, sklearn, plotly, openpyxl, thefuzz; print('OK')"
```

---

## 5. Konfigurasi API AI

Buka file `.env` yang sudah tersedia di root proyek, lalu isi dengan API key Anda:

```env
AI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
AI_API_URL=https://generativelanguage.googleapis.com/v1beta/models
AI_MODEL=gemini-2.5-flash
```

### Penjelasan Variabel `.env`

| Variabel | Keterangan | Contoh Nilai |
|---|---|---|
| `AI_API_KEY` | API Key dari Google AI Studio | `AIzaSy...` |
| `AI_API_URL` | Endpoint API Google AI Studio | `https://generativelanguage.googleapis.com/v1beta/models` |
| `AI_MODEL` | Nama model yang digunakan | `gemini-2.5-flash`, `gemini-1.5-flash`, `gemini-1.5-pro` |

> **Catatan:** Fitur prediksi, scoring, dan rekomendasi berbasis aturan **tetap berfungsi tanpa API key**. Hanya fitur "AI Consultant Report" yang membutuhkan API key.

### Kompatibilitas API
Aplikasi ini dioptimalkan untuk menggunakan **Google AI Studio (Gemini REST API)**, termasuk model:
- Gemini 2.5 Flash (`gemini-2.5-flash`)
- Gemini 1.5 Flash (`gemini-1.5-flash`)
- Gemini 1.5 Pro (`gemini-1.5-pro`)


---

## 6. Cara Menjalankan Aplikasi

```bash
streamlit run app.py
```

Aplikasi akan otomatis terbuka di browser pada alamat:
```
http://localhost:8501
```

---

## 7. Format Data Excel

### Ketentuan Umum
- Format file: `.xlsx` (Excel 2007 ke atas)
- Sheet akan **terdeteksi otomatis**
- Jika hanya ada satu sheet, langsung dibaca
- Jika ada beberapa sheet, pengguna memilih via dropdown
- Nama kolom **tidak harus persis sama** — sistem menggunakan fuzzy matching

### Kolom yang Didukung

Tabel berikut menunjukkan nama kolom yang dikenali secara otomatis oleh sistem. Anda bisa menggunakan nama kolom dalam Bahasa Indonesia maupun Inggris.

| Kolom Kanonik | Nama Kolom yang Dikenali |
|---|---|
| `product` | Product, Product Name, Nama Produk, Item, Item Name, Goods |
| `sku` | SKU, Item Code, Kode Produk, Product Code, Article, Part Number |
| `category` | Category, Kategori, Group, Type, Product Type, Segment |
| `warehouse` | Warehouse, Gudang, Location, Lokasi, Depot, Store |
| `date` | Date, Tanggal, Periode, Period, Month, Bulan |
| `sales` | Sales, Penjualan, Qty Sold, Quantity Sold, Units Sold, Sold |
| `stock` | Stock, Stok, Inventory, Inventori, On Hand, Closing Stock, Qty On Hand |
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
- Kolom yang tidak ditemukan **tidak akan menyebabkan aplikasi crash** — hanya sebagian analisis yang tidak akan tampil
- Data numerik dengan format teks (misalnya "1.500" dengan titik sebagai pemisah ribuan) akan dikonversi otomatis
- Baris kosong sepenuhnya akan diabaikan
- Kolom kosong sepenuhnya akan diabaikan

---

## 8. Penjelasan Fitur Aplikasi

Aplikasi terdiri dari **5 seksi** yang tampil dalam satu halaman dari atas ke bawah.

---

### Seksi ① — Upload Excel Data

**Fungsi:** Mengunggah file Excel sebagai sumber data.

**Cara kerja:**
1. Klik area upload atau drag & drop file `.xlsx`
2. Sistem membaca semua sheet secara otomatis
3. Jika hanya ada 1 sheet → langsung diproses
4. Jika ada lebih dari 1 sheet → muncul dropdown pilihan sheet
5. Setelah sheet dipilih, sistem melakukan **fuzzy matching** untuk mendeteksi kolom
6. Hasil mapping kolom ditampilkan di expander "Column Mapping Details"

**Output yang ditampilkan:**
- Jumlah baris dan kolom yang berhasil dibaca
- Tabel mapping kolom (nama asli → nama kanonik)
- Peringatan jika ada kolom yang tidak ditemukan
- Preview 5 baris pertama data

---

### Seksi ② — AI Analysis — Prediction Summary

**Fungsi:** Menampilkan ringkasan hasil analisis prediktif.

**5 KPI Card di bagian atas:**

| Card | Keterangan | Warna Indikator |
|---|---|---|
| Total SKUs | Jumlah SKU/produk unik yang dianalisis | Biru (netral) |
| High Stockout Risk | Jumlah SKU dengan risiko kehabisan stok TINGGI | Merah jika > 0, Hijau jika 0 |
| Overstocked | Jumlah SKU yang kelebihan stok | Kuning jika > 0, Hijau jika 0 |
| Dead Stock | Jumlah SKU dengan penjualan nol/sangat rendah | Kuning jika > 0, Hijau jika 0 |
| Capital Tied (Overstock) | Estimasi modal yang tertahan di stok berlebih | Ungu |

**5 Tab Detail:**

#### Tab 📈 Demand Forecast
- Bar chart prediksi permintaan periode berikutnya per SKU
- Warna berbeda untuk metode: Linear Regression (biru) vs Rolling Average (ungu)
- Tabel detail dengan kolom: SKU, Forecast Demand, Method

#### Tab ⚠️ Stockout Risk
- Scatter plot: sumbu X = Days of Inventory, sumbu Y = Daily Sales
- Warna titik: Merah (HIGH), Kuning (MEDIUM), Hijau (LOW)
- Tabel dengan highlight warna per tingkat risiko

#### Tab 📦 Overstock
- Bar chart kelebihan kuantitas per SKU (hanya yang overstock)
- Tabel lengkap dengan kolom: avg_stock, daily_sales, ideal_stock, excess_qty, tied_capital

#### Tab 💀 Dead Stock
- Pie chart proporsi SKU aktif vs dead stock
- Tabel detail dengan kolom: total_sales, periods, zero_periods, dead_stock

#### Tab ⏱️ Lead Time
- Grouped bar chart: Lead Time vs Days of Inventory per SKU
- Memperlihatkan apakah stok cukup untuk menutup waktu tunggu supplier
- Tabel dengan kolom: avg_lead_time, days_of_inventory, delay_risk

---

### Seksi ③ — Business Health Score

**Fungsi:** Menampilkan skor kesehatan bisnis supply chain secara holistik dalam skala 0–100.

**Gauge Chart (kiri):**
- Menampilkan skor dalam bentuk speedometer
- Zona warna: Merah (0–40), Kuning (40–60), Biru (60–80), Hijau (80–100)

**Score Breakdown Bar Chart (kanan):**
- Menampilkan kontribusi masing-masing komponen
- Warna batang: Hijau (≥70), Kuning (40–69), Merah (<40)

**Label Skor:**

| Skor | Label | Warna |
|---|---|---|
| 80–100 | Excellent | Hijau |
| 60–79 | Good | Biru |
| 40–59 | Warning | Kuning |
| 0–39 | Critical | Merah |

**Penjelasan Otomatis:**
Sistem menghasilkan bullet poin penjelasan dalam bahasa Inggris berdasarkan kondisi aktual data, misalnya berapa SKU berisiko tinggi, apakah turnover baik, dsb.

---

### Seksi ④ — Recommendations

**Fungsi:** Tabel rekomendasi terstruktur berbasis aturan (tidak membutuhkan API key).

**Kolom tabel:**

| Kolom | Keterangan |
|---|---|
| Priority | 🔴 HIGH / 🟡 MEDIUM / 🟢 LOW |
| Problem | Masalah spesifik yang terdeteksi |
| Financial Impact | Estimasi dampak finansial dalam Rupiah |
| Business Impact | Dampak operasional/bisnis jika tidak ditangani |
| Suggested Action | Tindakan konkret yang disarankan |

**Kondisi yang memicu rekomendasi:**
- Stockout HIGH → prioritas 🔴 HIGH
- Stockout MEDIUM → prioritas 🟡 MEDIUM
- Overstock terdeteksi → prioritas 🟡 MEDIUM
- Dead stock terdeteksi → prioritas 🟡 MEDIUM
- Demand variability tinggi (CV > 1.0) → prioritas 🟡 MEDIUM
- Inventory turnover rendah (< 4x) → prioritas 🟢 LOW

---

### Seksi ⑤ — AI Consultant Report

**Fungsi:** Menghasilkan laporan strategis dari AI seperti Senior Supply Chain Consultant.

**Cara kerja:**
1. Klik tombol **"🤖 Generate AI Consultant Report"**
2. Sistem menyusun prompt dari **ringkasan metrik saja** (bukan seluruh dataframe)
3. Prompt dikirim ke AI Cloud API
4. Respons AI ditampilkan dalam format Markdown

**Isi laporan AI mencakup:**
- 4–6 rekomendasi berprioritas
- Setiap rekomendasi berisi: Problem, Impact, Estimasi Financial Impact (Rupiah), Priority, Suggested Action
- Fokus pada: working capital, cash flow, optimasi inventori, peluang revenue, efisiensi operasional

**Jika API key belum dikonfigurasi:**
- Muncul pesan peringatan dengan instruksi pengaturan
- Fitur lain tetap berjalan normal

---

## 9. Penjelasan Setiap File

---

### `app.py` — File Utama

File entry point aplikasi Streamlit. Mengatur seluruh alur tampilan dari atas ke bawah.

**Fungsi-fungsi internal:**

| Fungsi | Keterangan |
|---|---|
| `metric_card(label, value, sub, border_color)` | Menghasilkan HTML kartu KPI dengan warna border dinamis |
| `risk_badge(risk)` | Menghasilkan HTML badge berwarna untuk level risiko |
| `render_gauge(score, label, color)` | Membuat Plotly gauge chart untuk Business Health Score |
| `render_component_bar(components)` | Membuat horizontal bar chart untuk breakdown skor |

**Alur eksekusi:**
```
Upload File
    ↓
read_excel() → auto_select_sheet() → map_columns()
    ↓
build_summary()    ← prediction_engine
    ↓
calculate_score()  ← scoring_engine
    ↓
generate_recommendations() ← recommendation_engine
    ↓
Render semua seksi ke halaman
    ↓ (opsional, saat tombol diklik)
get_ai_recommendations() ← ai_service
```

---

### `services/prediction_engine.py` — Mesin Prediksi

Berisi semua logika analitik supply chain.

**Fungsi utama:**

| Fungsi | Input | Output |
|---|---|---|
| `prepare(df)` | DataFrame mentah | DataFrame bersih dengan tipe data yang benar |
| `forecast_demand(df)` | DataFrame | DataFrame: SKU, forecast_demand, method |
| `stockout_risk(df)` | DataFrame | DataFrame: SKU, daily_sales, days_of_inventory, stockout_risk |
| `overstock_analysis(df)` | DataFrame | DataFrame: SKU, excess_qty, tied_capital, overstock (bool) |
| `dead_stock_analysis(df)` | DataFrame | DataFrame: SKU, total_sales, zero_periods, dead_stock (bool) |
| `lead_time_analysis(df)` | DataFrame | DataFrame: SKU, avg_lead_time, days_of_inventory, delay_risk |
| `build_summary(df)` | DataFrame | Dict berisi semua metrik + DataFrame detail |

**Konstanta:**
- `OVERSTOCK_DAYS = 60` — stok > 60 hari penjualan = overstock
- `DEFAULT_LEAD_TIME = 7` — lead time default jika kolom tidak ada
- Dead stock threshold: 80% periode dengan penjualan = 0

---

### `services/scoring_engine.py` — Mesin Scoring

Menghitung Business Health Score dari 0–100 menggunakan bobot tertimbang.

**Bobot Komponen:**

| Komponen | Bobot | Cara Hitung |
|---|---|---|
| Demand Stability | 25% | Skor = (1 - CV/2) × 100. CV = koefisien variasi penjualan |
| Inventory Turnover | 25% | Skor = (turnover / 12) × 100, maksimal 100 |
| Stockout Risk | 20% | Penalti: (HIGH×2 + MEDIUM×1) / (total_produk×2) |
| Overstock Control | 15% | Skor = (1 - rasio overstock) × 100 |
| Dead Stock Control | 15% | Skor = (1 - rasio dead stock) × 100 |

**Fungsi:**

| Fungsi | Keterangan |
|---|---|
| `calculate_score(metrics)` | Fungsi utama — mengembalikan dict lengkap: score, label, color, components, explanation |
| `_label(score)` | Mengkonversi angka ke label (Excellent/Good/Warning/Critical) + warna hex |
| `_explain(...)` | Menghasilkan daftar bullet poin penjelasan dalam bahasa Inggris |

---

### `services/recommendation_engine.py` — Mesin Rekomendasi

Menghasilkan tabel rekomendasi terstruktur tanpa membutuhkan AI API.

**Logika rekomendasi:**

```
high_stockout > 0      → Rekomendasi HIGH: naikkan PO segera
medium_stockout > 0    → Rekomendasi MEDIUM: review reorder point
overstock_count > 0    → Rekomendasi MEDIUM: kurangi pembelian
dead_stock_count > 0   → Rekomendasi MEDIUM: clearance / write-off
demand_cv > 1.0        → Rekomendasi MEDIUM: pisahkan SKU erratic
inventory_turnover < 4 → Rekomendasi LOW: review Min/Max level
Tidak ada masalah      → Rekomendasi LOW: lanjutkan monitoring
```

**Estimasi finansial:**
- Setiap SKU HIGH stockout → estimasi potensi lost sales: Rp 50.000.000
- Setiap SKU MEDIUM stockout → estimasi risiko: Rp 25.000.000
- Overstock → menggunakan `tied_capital` dari prediction engine
- Dead stock → estimasi write-off: Rp 15.000.000 per SKU

---

### `services/ai_service.py` — Layanan AI

Mengelola komunikasi dengan AI Cloud API.

**Fungsi:**

| Fungsi | Keterangan |
|---|---|
| `_build_prompt(metrics, score_result)` | Menyusun prompt dari ringkasan metrik (bukan raw data) |
| `get_ai_recommendations(metrics, score_result)` | Mengirim request ke API, mengembalikan (success: bool, content: str) |

**Konfigurasi request:**
- `temperature: 0.4` — respons fokus dan konsisten, tidak terlalu kreatif
- `max_tokens: 1800` — cukup untuk 4–6 rekomendasi detail
- `timeout: 60 detik` — batas waktu tunggu respons

**Penanganan error:**
- API key tidak dikonfigurasi → pesan instruksi
- Timeout → pesan retry
- HTTP error → menampilkan status code dan pesan error
- Format respons tidak valid → pesan error spesifik

---

### `utils/excel_reader.py` — Pembaca Excel

Menangani pembacaan dan pemetaan kolom dari file Excel.

**Fungsi:**

| Fungsi | Keterangan |
|---|---|
| `read_excel(uploaded_file)` | Membaca semua sheet, menghapus baris/kolom kosong, mengembalikan `dict[sheet_name: DataFrame]` |
| `auto_select_sheet(sheets)` | Jika 1 sheet → langsung return. Jika >1 → tampilkan selectbox |
| `map_columns(df)` | Fuzzy matching nama kolom → mengembalikan (mapped_df, mapping_dict, missing_list) |

**Cara kerja fuzzy matching:**
1. Setiap kolom aktual dibandingkan dengan semua alias yang tersedia
2. Menggunakan algoritma Levenshtein distance via library `thefuzz`
3. Jika skor kecocokan ≥ 70% → kolom dianggap cocok
4. Kolom dengan skor tertinggi untuk setiap kategori yang dipilih

**Konstanta:**
- `SCORE_THRESHOLD = 70` — skor minimum fuzzy match yang diterima

---

### `utils/helpers.py` — Utilitas Umum

Fungsi-fungsi kecil yang digunakan di banyak tempat.

| Fungsi | Keterangan |
|---|---|
| `safe_divide(num, den, fallback)` | Pembagian aman, menghindari ZeroDivisionError |
| `format_currency(value, prefix)` | Format angka ke string mata uang, default `Rp` |
| `format_number(value, decimals)` | Format angka dengan pemisah ribuan |
| `risk_color(risk)` | Mengkonversi HIGH/MEDIUM/LOW ke kode warna hex |
| `score_label(score)` | Mengkonversi skor 0–100 ke label + warna |
| `coerce_numeric(df, cols)` | Paksa kolom tertentu menjadi numerik, error → NaN |
| `coerce_dates(df, col)` | Parse kolom tanggal ke format datetime |
| `fillna_defaults(df)` | Isi NaN: string → "Unknown", numerik → 0 |

---

## 10. Logika Prediksi & Scoring

### Demand Forecast

Sistem memilih metode prediksi berdasarkan jumlah data yang tersedia per SKU:

```
Jumlah data >= 3 periode  →  Linear Regression
Jumlah data 1-2 periode   →  Rolling Average (rata-rata 3 periode terakhir)
Tidak ada data            →  Forecast = 0 (ditandai "No Data")
```

**Linear Regression:**
- Menggunakan indeks waktu ordinal (0, 1, 2, ...) sebagai variabel X
- Target Y adalah nilai penjualan historis
- Prediksi dibuat untuk periode N+1
- Nilai negatif diklamping ke 0

**Rolling Average:**
- Rata-rata dari hingga 3 data penjualan terakhir

---

### Stockout Risk

```
Days of Inventory  =  Rata-rata Stok  /  Rata-rata Penjualan Harian

Penjualan Harian   =  Total Penjualan  /  Jumlah Periode

Klasifikasi Risiko:
  Days of Inventory < Lead Time         →  HIGH
  Days of Inventory < Lead Time × 2     →  MEDIUM
  Days of Inventory >= Lead Time × 2    →  LOW
```

Jika kolom `lead_time` tidak ada, menggunakan nilai default 7 hari.

---

### Overstock Analysis

```
Ideal Stock  =  Penjualan Harian  ×  60 hari

Overstock    =  True jika Rata-rata Stok > Ideal Stock

Excess Qty   =  Rata-rata Stok - Ideal Stock  (diklamping ke 0)

Tied Capital =  Excess Qty  ×  Rata-rata Harga Pokok
```

---

### Dead Stock Detection

```
Zero Ratio  =  Jumlah Periode Penjualan Nol  /  Total Periode

Dead Stock  =  True jika:
               Total Penjualan == 0
               ATAU Zero Ratio >= 80%
```

---

### Lead Time Delay Risk

```
Delay Risk:
  Days of Inventory < Avg Lead Time          →  HIGH
  Days of Inventory < Avg Lead Time × 1.5    →  MEDIUM
  Days of Inventory >= Avg Lead Time × 1.5   →  LOW
```

---

### Business Health Score

**Formula lengkap:**

```
1. Demand Stability Score  =  max(0, min(100, (1 - CV/2) × 100))
   CV = std(penjualan) / mean(penjualan)

2. Turnover Score          =  min(100, (turnover / 12) × 100)
   Turnover = total_sales / avg_stock

3. Stockout Score          =  max(0, (1 - penalty) × 100)
   Penalty = (HIGH_count×2 + MEDIUM_count×1) / (total_SKU×2)

4. Overstock Score         =  max(0, (1 - overstock_count/total_SKU) × 100)

5. Dead Stock Score        =  max(0, (1 - dead_count/total_SKU) × 100)

TOTAL SCORE =
    Demand Stability Score  × 0.25
  + Turnover Score          × 0.25
  + Stockout Score          × 0.20
  + Overstock Score         × 0.15
  + Dead Stock Score        × 0.15
```

---

## 11. Integrasi AI Cloud

### Cara Kerja

Sistem **tidak pernah mengirim seluruh dataframe** ke AI. Yang dikirim hanya ringkasan metrik berupa teks, seperti:

```
Business Health Score: 68.2/100 (Good)
Total SKUs analyzed: 10
SKUs at HIGH stockout risk: 2
SKUs at MEDIUM stockout risk: 3
Overstocked SKUs: 1
Estimated capital tied in overstock: Rp 45,000,000
Dead stock SKUs: 0
Demand variability (CV): 0.58
Inventory turnover rate: 3.2
...
```

### Peran AI dalam Prompt

AI diperintahkan untuk berperan sebagai **Senior Supply Chain Consultant dengan pengalaman 20+ tahun** dan diminta menghasilkan 4–6 rekomendasi dengan format:

- **Problem** — Masalah spesifik
- **Impact** — Dampak bisnis
- **Estimated Financial Impact** — Dalam Rupiah
- **Priority** — HIGH / MEDIUM / LOW
- **Suggested Action** — Langkah konkret

### Mengubah Model AI

Edit file `.env`:
```env
AI_MODEL=gpt-4o          # Untuk kualitas lebih tinggi
AI_MODEL=gpt-4o-mini     # Lebih hemat (default)
AI_MODEL=gpt-3.5-turbo   # Opsi ekonomis
```

---

## 12. Troubleshooting

### ❌ `ModuleNotFoundError: No module named 'thefuzz'`
```bash
pip install thefuzz python-Levenshtein
```

### ❌ `ModuleNotFoundError: No module named 'streamlit'`
```bash
pip install -r requirements.txt
```

### ❌ File Excel tidak terbaca
- Pastikan format file adalah `.xlsx` (bukan `.xls` atau `.csv`)
- Pastikan file tidak dalam keadaan terbuka/terkunci oleh aplikasi lain
- Coba simpan ulang file Excel dari Microsoft Excel atau Google Sheets

### ❌ Semua kolom muncul sebagai "not found"
- Periksa nama kolom di Excel — pastikan tidak ada spasi berlebih di awal/akhir
- Coba ganti nama kolom ke nama yang lebih standar (lihat tabel di Seksi 7)
- Threshold fuzzy matching adalah 70% — kolom dengan nama sangat berbeda tidak akan terdeteksi

### ❌ AI Consultant Report tidak muncul / error
- Pastikan `AI_API_KEY` sudah diisi di file `.env`
- Pastikan aplikasi dapat terhubung ke internet
- Periksa apakah API key masih aktif dan memiliki kredit
- Coba ganti `AI_MODEL` ke model yang berbeda

### ⚠️ Prediksi tidak akurat / hasilnya 0
- Pastikan kolom `sales` dan `stock` terdeteksi dengan benar
- Data dengan hanya 1 baris per SKU akan menggunakan Rolling Average
- Nilai negatif pada data akan dianggap 0

### ⚠️ FutureWarning dari pandas
Tidak berpengaruh pada fungsi aplikasi. Peringatan ini muncul di terminal saja dan sudah ditangani di kode terbaru.

---

## 13. Pengembangan Lanjutan

Berikut beberapa ide untuk pengembangan fitur selanjutnya:

### Fitur yang Bisa Ditambahkan

| Fitur | Estimasi Kesulitan | Keterangan |
|---|---|---|
| Export laporan ke PDF/Excel | Rendah | Gunakan `openpyxl` atau `reportlab` |
| Perbandingan multi-periode | Sedang | Upload 2 file untuk trend comparison |
| Filter per warehouse/kategori | Rendah | Tambahkan `st.multiselect` di sidebar |
| Notifikasi email otomatis | Sedang | Gunakan `smtplib` untuk kirim alert |
| Integrasi database | Tinggi | Ganti file upload dengan koneksi SQLAlchemy |
| Forecast lebih canggih (ARIMA, Prophet) | Tinggi | Tambahkan `statsmodels` atau `prophet` |
| Dashboard multi-user | Tinggi | Gunakan autentikasi + database |
| Bahasa Indonesia penuh di UI | Rendah | Ganti semua teks di `app.py` |

### Cara Mengubah Bobot Scoring

Edit `services/scoring_engine.py`:
```python
WEIGHTS = {
    "demand_stability":   0.25,  # Ubah sesuai kebutuhan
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
    "sales": ["sales", "penjualan", "qty sold", "nama_baru_anda"],  # tambah di sini
    ...
}
```

### Cara Mengubah Threshold Overstock

Edit `services/prediction_engine.py`:
```python
OVERSTOCK_DAYS = 60  # Ubah ke 45 atau 90 sesuai kebijakan perusahaan
```

---

## Catatan Versi

| Versi | Tanggal | Perubahan |
|---|---|---|
| 1.0.0 | 2026-07-04 | Rilis pertama — semua fitur dasar |

---

*Dokumentasi ini ditulis untuk Supply Chain Intelligence Platform v1.0.0*
*Dibuat dengan Python 3.12 + Streamlit*
