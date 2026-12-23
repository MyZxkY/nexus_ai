# NEXUS AI — sambungkan toko reseller BangunWeb

Halaman **Store AI** memakai Storefront API dari BangunWeb Mitra Kit. Ini terpisah dari provider router yang sudah dipakai halaman chat utama.

## Streamlit Secrets

Buka pengaturan Secrets aplikasi Streamlit dan tambahkan:

```toml
BANGUNWEB_TOKO_API_URL = "https://alamat-toko-dari-panel"
BANGUNWEB_TOKO_PUBLISHABLE_KEY = "pk_live_..."
```

Ambil alamat toko dan kunci publik dari panel mitra → **Saluran → Website sendiri**. Daftarkan origin/domain aplikasi NEXUS di panel toko bila diminta.

**Jangan** memasukkan `sk_live_...` ke browser atau ke secrets publik. Jangan mengganti `BANGUNWEB_API_KEY` yang lama: itu adalah kredensial router AI, bukan publishable key storefront.

## Fitur halaman Store AI

- Daftar / masuk akun pelanggan toko melalui API resmi.
- Menampilkan paket saldo dan harga final dari server.
- Membuat tagihan QRIS, menampilkan QR, dan mengecek status pembayaran.
- Menampilkan saldo, token, status verifikasi email, dan riwayat transaksi.
- Membuat kunci API pelanggan dan menggunakannya untuk chat dengan model yang dijual toko.

Kunci API pelanggan ditampilkan sekali setelah dibuat. Simpan dengan aman. Kunci tersebut tidak disimpan ke database NEXUS; hanya berada di sesi Streamlit saat ini.

## Catatan

Store AI memakai akun pelanggan BangunWeb yang terpisah dari akun login workspace NEXUS. Pembayaran, saldo, harga, dan otorisasi tetap diputuskan oleh server toko BangunWeb.