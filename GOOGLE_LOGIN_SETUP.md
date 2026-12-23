# Konfigurasi login Google NEXUS AI

Login memakai OpenID Connect (OIDC) bawaan Streamlit.

## Google Cloud

1. Buka Google Cloud Console dan pilih/buat project.
2. Buka Google Auth Platform, lengkapi Branding dan Audience.
3. Buat OAuth Client ID bertipe Web application.
4. Tambahkan Authorized redirect URI: `https://nexus-aifree.streamlit.app/oauth2callback`
5. Salin Client ID dan Client Secret. Jangan commit keduanya.

## Streamlit Community Cloud

Buka aplikasi NEXUS AI → Manage app → Settings → Secrets. Tambahkan:

```toml
[auth]
redirect_uri = "https://nexus-aifree.streamlit.app/oauth2callback"
cookie_secret = "BUAT_RANDOM_SECRET_PANJANG_MINIMAL_32_BYTE"
client_id = "CLIENT_ID_DARI_GOOGLE"
client_secret = "CLIENT_SECRET_DARI_GOOGLE"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

Gunakan random cookie secret yang kuat dan jangan gunakan contoh literal. Setelah menyimpan Secrets, reboot aplikasi.

## Perilaku

- Login Google memakai cookie identitas Streamlit yang default-nya berlaku hingga 30 hari.
- Refresh halaman atau membuka tab baru pada browser yang sama tidak perlu login ulang selama cookie masih valid.
- Tombol Keluar menghapus cookie identitas NEXUS.
- Workspace dipetakan dari subject Google yang stabil.
- Ini hanya login identitas; tidak meminta izin membaca Gmail inbox.
- SQLite lokal belum menjadi penyimpanan permanen di Streamlit Community Cloud. Gunakan database eksternal sebelum menjanjikan penyimpanan riwayat jangka panjang lintas deployment.
