# NEXUS AI 3.1

NEXUS AI kini memiliki dashboard workspace, pencarian riwayat percakapan, pengelolaan judul chat, dan ringkasan aktivitas workspace. Upgrade ini tetap mempertahankan mode AI dan alur gratis berbasis OpenRouter.

Aplikasi asisten AI berbasis Streamlit dan OpenRouter. Dirancang agar dapat dijalankan dengan model gratis yang tersedia di katalog OpenRouter.


### JARVIS productivity features

- Pin conversations to keep important work at the top of chat history.
- Rename and search conversations, then export complete transcripts as Markdown or JSON.
- Export individual assistant answers as plain text.
- Rate assistant responses with thumbs up/down; ratings are stored per account and summarized in workspace analytics.
- Prompt Studio includes reusable templates for research, debugging, SQL, business strategy, security reviews, writing, interviews, planning, translation, and learning.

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
- Login Google melalui OpenID Connect bawaan Streamlit dengan cookie identitas hingga 30 hari; login username/password tetap tersedia sebagai opsi cadangan.
- Workspace SQLite terpisah per akun, sehingga riwayat dan memori tidak bercampur antar-akun. Saat pengguna membuka sesi browser baru setelah login, NEXUS otomatis memulihkan percakapan terakhir akun tersebut.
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

- **Ekspor percakapan** ke Markdown dan JSON langsung dari riwayat chat.
- **Backup & restore lengkap** kini menyertakan dokumen Knowledge Base selain percakapan dan memori.
- **Preferensi per akun** untuk mode AUTO/TEAM/COMPARE, model pilihan, kreativitas, dan riset web; otomatis dipulihkan saat login kembali.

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
OPENROUTER_API_KEY = "isi_api_key_openrouter"
BANGUNWEB_API_KEY = "bwr_live_isi_api_key_bangunweb"
```

Atur provider melalui pilihan **Provider AI** di sidebar NEXUS. OpenRouter memakai katalog model gratisnya, sedangkan BangunWeb memakai endpoint OpenAI-compatible `https://router.bangunweb.com/v1` dan menyinkronkan katalog dari `/models`. Model default BangunWeb adalah `bw-swift`; biaya/kuota mengikuti model dan saldo token akun BangunWeb.

Untuk Streamlit Community Cloud, tambahkan key yang ingin dipakai melalui **App settings → Secrets**. BangunWeb membutuhkan `BANGUNWEB_API_KEY`; OpenRouter tetap memakai `OPENROUTER_API_KEY`. Jangan pernah memasukkan API key ke kode, commit, screenshot publik, atau file yang dibagikan. File secrets lokal sudah diabaikan oleh Git melalui `.gitignore`.

## Memori dan tools

Memori tidak disimpan otomatis dari chat. Tambahkan sendiri melalui panel **Memori jangka panjang**; kamu dapat menghapus satu memori atau seluruhnya. Workspace menyimpan riwayat chat secara lokal, bisa dipilih kembali dari sidebar, dan dapat dihapus. Secara default database berada di `nexus_memory.db` dan file tersebut diabaikan Git. Lokasi database dapat diubah dengan environment variable `NEXUS_MEMORY_DB`.

Login Google menyimpan cookie identitas pada browser sehingga refresh halaman tidak meminta login ulang (masa berlaku default Streamlit hingga 30 hari). Riwayat dan memori masih memakai SQLite pada filesystem aplikasi; pada Streamlit Community Cloud, filesystem lokal bukan penyimpanan permanen dan data dapat hilang saat instance dibangun ulang. Persistensi data lintas deployment/perangkat membutuhkan database eksternal atau disk persisten.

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

Knowledge Base menerima beberapa dokumen teks, PDF, DOCX, XLSX/XLSM, dan PPTX. Konten dibagi menjadi potongan teks dan bagian yang paling relevan dipilih dengan pencocokan kata kunci lokal. Metadata dan potongan teks disimpan pada SQLite workspace masing-masing akun, sehingga dapat dimuat kembali setelah refresh atau sesi baru selama file database tetap tersedia. Fitur ini tidak memakai embedding atau database vektor, sehingga tetap gratis. Pada Streamlit Community Cloud, filesystem lokal dapat direset saat deployment/instance dibangun ulang; gunakan backup workspace atau disk/database persisten untuk penyimpanan jangka panjang.

## Privasi dan batasan sesi

Workspace dipisahkan berdasarkan ID sesi Streamlit yang dibuat acak. Ini bukan sistem autentikasi: data tidak dapat dipulihkan sebagai akun saat pengguna membuka sesi atau perangkat baru. Jangan menyimpan data sangat sensitif pada deployment publik. API key tetap harus disimpan di Streamlit Secrets atau environment variable.


## Login Google (OIDC)

Login Google memakai autentikasi OpenID Connect resmi Streamlit. Setelah konfigurasi aktif, pengguna masuk lewat akun Google dan cookie identitas bertahan saat halaman di-refresh (default hingga 30 hari). Jangan pernah menyimpan Client Secret atau cookie secret di Git.

1. Buat OAuth Client ID bertipe **Web application** di Google Cloud Console → Google Auth Platform → Clients.
2. Tambahkan Authorized redirect URI persis: `https://nexus-aifree.streamlit.app/oauth2callback`.
3. Di Streamlit Community Cloud buka aplikasi → **Settings → Secrets**, lalu tambahkan:

```toml
[auth]
redirect_uri = "https://nexus-aifree.streamlit.app/oauth2callback"
cookie_secret = "GANTI_DENGAN_RANDOM_SECRET_PANJANG"
client_id = "GOOGLE_CLIENT_ID"
client_secret = "GOOGLE_CLIENT_SECRET"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

4. Ganti tiga nilai rahasia dengan kredensial dari Google Cloud dan random secret yang kuat. Simpan, lalu reboot aplikasi.

Akun Google dipetakan ke satu workspace NEXUS berdasarkan subject OIDC yang stabil, bukan berdasarkan nama tampilan. Login username/password masih tersedia sebagai cadangan. Google login tidak memberi akses ke Gmail inbox atau email pengguna; hanya identitas profil yang dikembalikan oleh OIDC.

**Penting tentang penyimpanan:** cookie login bertahan setelah refresh, tetapi database SQLite akun/riwayat saat ini masih berada di filesystem aplikasi. Pada hosting dengan filesystem sementara, data dapat hilang saat instance dibangun ulang. Penyimpanan cloud permanen lintas deployment memerlukan database eksternal (misalnya PostgreSQL/Supabase) dan konfigurasi tambahan.

Database akun berada di `NEXUS_AUTH_DB` (default `nexus_accounts.db`). Database workspace per akun disimpan di `NEXUS_DATA_DIR` (default `nexus_users/`). Untuk hosting cloud, direktori tersebut harus memakai disk persisten yang didukung platform jika data perlu bertahan setelah restart/deployment. Tanpa disk persisten, akun dan riwayat dapat hilang ketika instance dibangun ulang. Untuk aplikasi publik, aktifkan HTTPS dan batasi akses admin/hosting; fitur ini bukan pengganti audit keamanan profesional.


## Ketahanan dan keamanan tambahan

- Koneksi SQLite memakai WAL untuk membantu akses baca/tulis bersamaan, busy timeout 15 detik, dan foreign-key enforcement.
- Respons API model divalidasi sebelum isi jawaban dibaca; respons JSON rusak atau struktur yang tidak sesuai ditangani sebagai error yang jelas agar fallback model dapat bekerja.
- Validasi upload menolak tipe data yang bukan bytes dan membatasi ukuran sebelum parser dokumen berjalan.
- Rust tetap bersifat opsional: NEXUS memakai implementasi Python sebagai fallback jika extension native tidak tersedia.
