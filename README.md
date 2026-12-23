# NEXUS AI 3.1

NEXUS AI kini memiliki dashboard workspace, pencarian riwayat percakapan, pengelolaan judul chat, dan ringkasan aktivitas workspace. Upgrade ini tetap mempertahankan mode AI dan alur gratis berbasis OpenRouter.

Aplikasi asisten AI berbasis Streamlit dan OpenRouter. Dirancang agar dapat dijalankan dengan model gratis yang tersedia di katalog OpenRouter.

## Fitur

- **AUTO mode** untuk percakapan dengan model pilihan atau router OpenRouter.
- **TEAM mode** dengan peran Analyst, Critic, dan Solution Designer serta sintesis jawaban.
- **COMPARE mode** untuk melihat dua model gratis berdampingan dan meminta sintesis NEXUS.
- Riset web publik gratis melalui DuckDuckGo dengan tautan sumber yang dapat diperiksa.
- Backup dan restore seluruh workspace (percakapan dan memori) dalam satu berkas JSON.
- Ekspor percakapan ke JSON, Markdown, DOCX, dan PDF.
- Sinkronisasi otomatis katalog model gratis OpenRouter untuk endpoint chat completions; hanya varian `:free` dengan input/output teks dan parameter yang kompatibel.
- Urutan model berdasarkan popularitas katalog; fallback hingga enam kandidat gratis di AUTO, TEAM, dan COMPARE. AUTO memberi peringkat kandidat fallback berdasarkan jenis tugas (coding, analisis, kreatif, umum) dan metadata kemampuan model, termasuk dukungan gambar. Katalog di-cache 15 menit dan dapat diperbarui manual.
- Lampiran TXT, MD, CSV, JSON, PDF, DOCX, XLSX, XLSM, PPTX, PY, HTML, CSS, JS, PNG, JPG, JPEG, dan WEBP.
- Login/register/logout akun NEXUS dengan username unik dan password hash PBKDF2-HMAC-SHA256 bersalt.
- Workspace SQLite terpisah per akun, sehingga riwayat dan memori tidak bercampur antar-akun.
- Pencarian riwayat, pengubahan judul, dan ekspor JSON.
- Privacy & Security Center untuk menghapus seluruh data sesi aktif.
- Knowledge Base multi-dokumen dengan retrieval lokal berbasis relevansi kata kunci; konteks dokumen disisipkan ke jawaban tanpa layanan embedding berbayar.
- Intelligence Analytics lokal: percobaan model, jawaban sukses, jumlah fallback, dan waktu respons.
- Dashboard workspace yang menampilkan jumlah percakapan, pesan tersimpan, dan memori.
- API key dari Streamlit Secrets atau environment variable.
- Memori jangka panjang opsional yang disimpan lokal menggunakan SQLite; pengguna mengatur sendiri isi dan penghapusannya.
- Kalkulator aman untuk operasi aritmetika dan fungsi matematika umum.
- Pratinjau CSV, indikator sel kosong, statistik kolom numerik, dan grafik tren sederhana.
- Ekstraksi teks dokumen Excel (XLSX/XLSM) dan PowerPoint (PPTX).
- Lampiran gambar (PNG/JPG/WEBP) untuk analisis multimodal pada model vision yang kompatibel.
- Riset web publik gratis melalui DuckDuckGo dengan tautan sumber yang dapat diperiksa.
- Prompt Studio berisi template riset, review kode, analisis dokumen, rencana proyek, dan pembelajaran.
- AUTO fallback ke beberapa model gratis saat model utama gagal.
- Batas panjang prompt dan lampiran (5 MB) untuk menjaga permintaan tetap terkendali.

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

## Memori dan tools

Memori tidak disimpan otomatis dari chat. Tambahkan sendiri melalui panel **Memori jangka panjang**; kamu dapat menghapus satu memori atau seluruhnya. Workspace menyimpan riwayat chat secara lokal, bisa dipilih kembali dari sidebar, dan dapat dihapus. Secara default database berada di `nexus_memory.db` dan file tersebut diabaikan Git. Lokasi database dapat diubah dengan environment variable `NEXUS_MEMORY_DB`.

Penyimpanan sesi menggunakan direktori sementara server. Ini membantu mencegah kebocoran antar-sesi, tetapi tidak memberikan akun/login atau sinkronisasi lintas perangkat. Pada hosting dengan filesystem sementara, data dapat hilang saat instance dibangun ulang atau tidur. Persistensi cloud lintas deployment membutuhkan database eksternal dan konfigurasi kredensial.

Kalkulator di **Tools cepat** hanya menerima operasi dan fungsi matematika yang diizinkan; ia tidak menjalankan kode Python arbitrer.

## Pemeriksaan otomatis

GitHub Actions menjalankan instalasi dependensi, pemeriksaan sintaks seluruh modul runtime, verifikasi import autentikasi/workspace/router, dan unit test untuk autentikasi serta pemeringkatan model pada setiap push ke `main` dan pull request.

## Biaya dan batas layanan

Aplikasi dan workflow pemeriksaan ini tidak memerlukan biaya berlangganan tambahan. Namun, ketersediaan model gratis, kuota, rate limit, dan kebijakan provider ditentukan oleh OpenRouter dan dapat berubah. Pastikan model berlabel gratis sebelum digunakan; aplikasi tidak dapat menjamin layanan provider selalu tersedia.

## Keamanan

- Jangan menonaktifkan perlindungan XSRF/CORS bawaan Streamlit pada deployment publik.
- Jangan commit `.env` atau `.streamlit/secrets.toml`.
- Rotasi API key segera jika pernah terpublikasi.


## Knowledge Base

Knowledge Base menerima beberapa dokumen teks, PDF, DOCX, XLSX/XLSM, dan PPTX. Konten dibagi menjadi potongan teks dan bagian yang paling relevan dipilih dengan pencocokan kata kunci lokal. Fitur ini tidak memakai embedding atau database vektor, sehingga tetap gratis dan berjalan di sesi browser yang sama.

## Privasi dan batasan sesi

Workspace dipisahkan berdasarkan ID sesi Streamlit yang dibuat acak. Ini bukan sistem autentikasi: data tidak dapat dipulihkan sebagai akun saat pengguna membuka sesi atau perangkat baru. Jangan menyimpan data sangat sensitif pada deployment publik. API key tetap harus disimpan di Streamlit Secrets atau environment variable.


## Akun NEXUS

Pengguna dapat membuat akun dengan username 3–30 karakter (`a-z`, angka, titik, `_`, `-`) dan password 10–128 karakter. Password tidak disimpan dalam bentuk teks; NEXUS menyimpan hash PBKDF2-HMAC-SHA256 dengan salt acak per akun. Login, registrasi, dan logout tersedia langsung di halaman aplikasi. Belum tersedia verifikasi email, reset password, atau pemulihan akun.

Database akun berada di `NEXUS_AUTH_DB` (default `nexus_accounts.db`). Database workspace per akun disimpan di `NEXUS_DATA_DIR` (default `nexus_users/`). Untuk hosting cloud, direktori tersebut harus memakai disk persisten yang didukung platform jika data perlu bertahan setelah restart/deployment. Tanpa disk persisten, akun dan riwayat dapat hilang ketika instance dibangun ulang. Untuk aplikasi publik, aktifkan HTTPS dan batasi akses admin/hosting; fitur ini bukan pengganti audit keamanan profesional.
