# NEXUS AI

Aplikasi chat AI berbasis Streamlit dan OpenRouter.

## Fitur
- AUTO mode dengan pilihan model OpenRouter.
- TEAM mode dengan peran Analyst, Critic, dan Solution Designer.
- Deteksi model gratis dari katalog OpenRouter.
- Lampiran TXT, MD, CSV, JSON, PDF, DOCX, dan file kode.
- Ekspor percakapan ke JSON.
- API key dibaca dari Streamlit Secrets atau environment variable.

## Menjalankan lokal
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Konfigurasi API key
Buat `.streamlit/secrets.toml`:
```toml
OPENROUTER_API_KEY = "isi_api_key_kamu"
```

Jangan commit file `secrets.toml` ke GitHub. Untuk Streamlit Community Cloud, masukkan
`OPENROUTER_API_KEY` melalui menu App settings > Secrets.

## Catatan biaya
Kode ini tidak memerlukan layanan berbayar. Pilih model yang ditandai gratis pada OpenRouter.
Ketersediaan model, limit, dan kebijakan gratis mengikuti OpenRouter dan dapat berubah.
