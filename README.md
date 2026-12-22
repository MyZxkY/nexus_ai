# NEXUS AI

Aplikasi asisten AI berbasis Streamlit dan OpenRouter. Dirancang agar dapat dijalankan dengan model gratis yang tersedia di katalog OpenRouter.

## Fitur

- **AUTO mode** untuk percakapan dengan model pilihan atau router OpenRouter.
- **TEAM mode** dengan peran Analyst, Critic, dan Solution Designer serta sintesis jawaban.
- Deteksi model gratis berdasarkan harga prompt dan completion yang dilaporkan katalog OpenRouter.
- Lampiran TXT, MD, CSV, JSON, PDF, DOCX, PY, HTML, CSS, dan JS.
- Riwayat percakapan selama sesi dan ekspor JSON.
- API key dari Streamlit Secrets atau environment variable.
- Batas panjang prompt untuk menjaga permintaan tetap terkendali.

## Menjalankan lokal

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

## Konfigurasi API key

Untuk lokal, buat `.streamlit/secrets.toml`:

```toml
OPENROUTER_API_KEY = "isi_api_key_kamu"
```

Atau atur environment variable `OPENROUTER_API_KEY`.

Untuk Streamlit Community Cloud, tambahkan key melalui **App settings → Secrets**. Jangan pernah memasukkan API key ke kode, commit, screenshot publik, atau file yang dibagikan. File secrets lokal sudah diabaikan oleh Git melalui `.gitignore`.

## Pemeriksaan otomatis

GitHub Actions menjalankan instalasi dependensi dan pemeriksaan sintaks Python pada setiap push ke `main` dan pull request.

## Biaya dan batas layanan

Aplikasi dan workflow pemeriksaan ini tidak memerlukan biaya berlangganan tambahan. Namun, ketersediaan model gratis, kuota, rate limit, dan kebijakan provider ditentukan oleh OpenRouter dan dapat berubah. Pastikan model berlabel gratis sebelum digunakan; aplikasi tidak dapat menjamin layanan provider selalu tersedia.

## Keamanan

- Jangan menonaktifkan perlindungan XSRF/CORS bawaan Streamlit pada deployment publik.
- Jangan commit `.env` atau `.streamlit/secrets.toml`.
- Rotasi API key segera jika pernah terpublikasi.
