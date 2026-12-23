"""NEXUS AI Storefront — reseller shop powered by BangunWeb Mitra Kit API."""
import os
import uuid
from datetime import datetime

import requests
import streamlit as st

st.set_page_config(page_title="NEXUS Store · AI", page_icon="✦", layout="wide")

def secret(name, default=""):
    try:
        value = st.secrets.get(name, default)
        if value:
            return str(value).strip()
    except Exception:
        pass
    return str(os.getenv(name, default) or "").strip()

API_URL = secret("BANGUNWEB_TOKO_API_URL").rstrip("/")
PUBLIC_KEY = secret("BANGUNWEB_TOKO_PUBLISHABLE_KEY")
TIMEOUT = 20

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');
.stApp{background:radial-gradient(ellipse at 82% -8%,rgba(32,115,139,.26),transparent 36%),radial-gradient(ellipse at 0% 45%,rgba(57,63,126,.14),transparent 32%),#070c15;color:#edf5ff;font-family:'DM Sans',sans-serif}
.block-container{max-width:1180px;padding:1.5rem 1.6rem 5rem}
h1,h2,h3{font-family:'Space Grotesk',sans-serif;letter-spacing:-.045em}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0d1928,#0a111d);border-right:1px solid rgba(126,190,215,.16)}
.nx-store-hero{position:relative;overflow:hidden;padding:clamp(25px,4vw,46px);border:1px solid rgba(104,215,232,.28);border-radius:27px;background:radial-gradient(circle at 85% 15%,rgba(63,203,225,.17),transparent 28%),linear-gradient(125deg,#122b3c 0%,#171b32 58%,#101c2c 100%);margin:4px 0 20px;box-shadow:0 20px 70px rgba(0,0,0,.2)}
.nx-store-hero:after{content:'✦';position:absolute;right:6%;top:10%;font-size:clamp(90px,16vw,170px);line-height:1;color:rgba(132,236,246,.07);text-shadow:0 0 55px rgba(84,219,240,.2);pointer-events:none}
.nx-store-hero small{display:inline-flex;align-items:center;gap:8px;letter-spacing:2.2px;color:#8ef1f5;font-weight:800;font-size:10px}
.nx-store-hero h1{font-size:clamp(34px,5.5vw,58px);line-height:1.02;margin:16px 0 12px;max-width:740px}
.nx-store-hero h1 span{background:linear-gradient(90deg,#a5f7f1,#a8b8ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.nx-store-hero p{color:#b7c9d9;max-width:650px;font-size:14px;line-height:1.8;margin-bottom:18px}
.nx-hero-tags{display:flex;flex-wrap:wrap;gap:8px}
.nx-hero-tags span{border:1px solid rgba(130,226,238,.2);background:rgba(8,22,35,.45);border-radius:999px;padding:7px 11px;color:#c8f5f6;font-size:10px;font-weight:700;letter-spacing:.4px}
.nx-section-head{display:flex;align-items:end;justify-content:space-between;gap:12px;margin:26px 0 14px}
.nx-section-head h2{margin:0;font-size:25px}
.nx-section-head p{margin:4px 0 0;color:#91a8bc;font-size:12px}
.nx-package{position:relative;overflow:hidden;padding:21px 19px 18px;border:1px solid rgba(111,165,196,.2);border-radius:19px;background:linear-gradient(155deg,rgba(20,36,53,.98),rgba(12,23,36,.98));min-height:178px;box-shadow:0 10px 30px rgba(0,0,0,.12);transition:transform .2s ease,border-color .2s ease,box-shadow .2s ease}
.nx-package:before{content:'';position:absolute;inset:0 0 auto;height:2px;background:linear-gradient(90deg,#67e4eb,#8d9eff,transparent)}
.nx-package:hover{transform:translateY(-3px);border-color:rgba(115,226,239,.48);box-shadow:0 15px 35px rgba(0,0,0,.22)}
.nx-package-name{font-size:12px;font-weight:800;letter-spacing:.7px;color:#c5d9e9;text-transform:uppercase}
.nx-package-value{font:700 27px/1.2 'Space Grotesk',sans-serif;color:#f4fbff;margin:13px 0 4px}
.nx-package-tokens{color:#85e8ee;font-size:12px;font-weight:700}
.nx-package-price{margin-top:18px;padding-top:13px;border-top:1px solid rgba(131,171,198,.13);font-size:17px;font-weight:800;color:#fff}
.nx-muted{color:#9aafc2;font-size:12px}
.stButton button,.stLinkButton a{border-radius:12px;min-height:43px;font-weight:700;transition:all .18s ease}
.stButton button[kind="primary"]{background:linear-gradient(110deg,#3bc9d7,#7789f6);border:0;color:#07111c}
.stButton button:hover{border-color:#78e6ed;transform:translateY(-1px)}
[data-testid="stMetric"]{background:linear-gradient(145deg,#122236,#0e1928);border:1px solid rgba(111,165,196,.22);border-radius:16px;padding:14px}
[data-testid="stMetricLabel"]{color:#9db4c8}
[data-testid="stTabs"] button{font-weight:700}
[data-testid="stChatMessage"]{border:1px solid rgba(111,165,196,.13);border-radius:15px;background:rgba(14,26,41,.72)}
div[data-testid="stExpander"]{border:1px solid rgba(111,165,196,.2);border-radius:14px;background:rgba(14,26,41,.45)}
hr{border-color:rgba(129,174,204,.14)}
@media(max-width:700px){.block-container{padding:.8rem .8rem 4rem}.nx-store-hero{padding:23px 20px;border-radius:19px}.nx-store-hero:after{right:-2%;top:17%;font-size:90px}.nx-package{min-height:155px;padding:17px}.nx-package-value{font-size:24px}}
@media(prefers-reduced-motion:reduce){.nx-package,.stButton button{transition:none}}
</style>
""", unsafe_allow_html=True)

def response_error_text(response):
    try:
        payload = response.json()
        error = payload.get("error", {})
        return str(error.get("message") or "HTTP " + str(response.status_code))
    except Exception:
        return "HTTP " + str(response.status_code)


def api(path, method="GET", body=None, customer=True, headers=None):
    if not API_URL or not PUBLIC_KEY:
        raise RuntimeError("Konfigurasi toko belum lengkap. Isi BANGUNWEB_TOKO_API_URL dan BANGUNWEB_TOKO_PUBLISHABLE_KEY di Streamlit Secrets.")
    h = {"X-Toko-Key": PUBLIC_KEY, "X-Mitra-Kit-Version": "NEXUS-AI/Store-1.0", "Accept": "application/json"}
    if customer and st.session_state.get("bw_access"):
        h["Authorization"] = "Bearer " + st.session_state.bw_access
    if headers:
        h.update(headers)
    response = requests.request(method, API_URL + "/toko/v1" + path, json=body, headers=h, timeout=TIMEOUT)
    if response.status_code == 401 and customer and st.session_state.get("bw_refresh"):
        refreshed = requests.post(API_URL + "/toko/v1/auth/refresh", json={"refresh_token": st.session_state.bw_refresh}, headers={"X-Toko-Key": PUBLIC_KEY, "X-Mitra-Kit-Version": "NEXUS-AI/Store-1.0"}, timeout=TIMEOUT)
        if refreshed.ok:
            data = refreshed.json()
            st.session_state.bw_access = data["access_token"]
            st.session_state.bw_refresh = data["refresh_token"]
            st.session_state.bw_customer = data["customer"]
            h["Authorization"] = "Bearer " + data["access_token"]
            response = requests.request(method, API_URL + "/toko/v1" + path, json=body, headers=h, timeout=TIMEOUT)
    if response.status_code == 204:
        return {}
    try:
        data = response.json()
    except ValueError:
        data = {}
    if not response.ok:
        error = data.get("error", {}) if isinstance(data, dict) else {}
        raise RuntimeError(str(error.get("message") or "Permintaan toko gagal (" + str(response.status_code) + ")."))
    return data

def save_session(data):
    st.session_state.bw_access = data["access_token"]
    st.session_state.bw_refresh = data["refresh_token"]
    st.session_state.bw_customer = data["customer"]

def rupiah(value):
    return "Rp" + f"{int(value or 0):,}".replace(",", ".")

st.markdown('<div class="nx-store-hero"><small>✦ NEXUS AI · OFFICIAL STORE</small><h1>Power up your <span>AI workspace.</span></h1><p>Isi saldo AI dengan mudah, bayar aman lewat QRIS, lalu lanjut ngobrol dengan model pilihanmu. Semua transaksi dan saldo tersinkron dari toko BangunWeb.</p><div class="nx-hero-tags"><span>✦ AI MODELS</span><span>◈ QRIS PAYMENT</span><span>⌁ LIVE BALANCE</span></div></div>', unsafe_allow_html=True)
st.page_link("app.py", label="← Kembali ke NEXUS AI Workspace", icon="✦", use_container_width=True)

if not API_URL or not PUBLIC_KEY:
    st.error("Toko belum tersambung ke akun reseller BangunWeb.")
    st.markdown("Tambahkan dua nilai dari panel mitra → **Saluran → Website sendiri** ke Streamlit Secrets:")
    st.code('BANGUNWEB_TOKO_API_URL = "https://alamat-toko-kamu"
BANGUNWEB_TOKO_PUBLISHABLE_KEY = "pk_live_..."')
    st.warning("Jangan masukkan kunci sk_live_ atau BANGUNWEB_API_KEY di halaman ini. Kunci publik pk_live_ memang untuk storefront.")
    st.stop()

try:
    store = api("/store", customer=False)
    package_data = api("/packages", customer=False)
    model_data = api("/models", customer=False)
    models = model_data.get("models", [])
except Exception as exc:
    st.error("Tidak dapat memuat toko: " + str(exc))
    st.stop()

store_name = store.get("name") or "NEXUS Store"
st.caption("Terhubung ke toko: **" + store_name + "**")
customer = st.session_state.get("bw_customer")

with st.sidebar:
    st.markdown("## ✦ NEXUS STORE")
    if customer:
        st.success("Masuk sebagai " + str(customer.get("name") or customer.get("email")))
        st.caption(customer.get("email", ""))
        balance = customer.get("balance", {})
        st.metric("Saldo AI", balance.get("display", "—"))
        if st.button("Keluar dari toko", use_container_width=True):
            for key in ("bw_access", "bw_refresh", "bw_customer", "bw_api_key", "bw_api_key_id"):
                st.session_state.pop(key, None)
            st.rerun()
    else:
        st.info("Masuk ke akun toko untuk membeli token dan memakai AI.")

if not customer:
    login_tab, register_tab = st.tabs(["Masuk", "Daftar"])
    with login_tab:
        with st.form("bw_store_login"):
            email = st.text_input("Email", key="bw_login_email")
            password = st.text_input("Password", type="password", key="bw_login_password")
            submit = st.form_submit_button("Masuk ke NEXUS Store", type="primary", use_container_width=True)
        if submit:
            try:
                save_session(api("/auth/login", "POST", {"email": email.strip(), "password": password}, customer=False))
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
    with register_tab:
        with st.form("bw_store_register"):
            name = st.text_input("Nama")
            email = st.text_input("Email", key="bw_register_email")
            password = st.text_input("Password (minimal 8 karakter)", type="password", key="bw_register_password")
            confirm = st.text_input("Ulangi password", type="password")
            submit = st.form_submit_button("Buat akun toko", type="primary", use_container_width=True)
        if submit:
            if password != confirm:
                st.error("Konfirmasi password tidak sama.")
            else:
                try:
                    save_session(api("/auth/register", "POST", {"name": name.strip(), "email": email.strip(), "password": password}, customer=False))
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
    st.divider()

st.markdown('<div class="nx-section-head"><div><h2>Pilih paket token</h2><p>Top up saldo dan lanjutkan aktivitas AI kamu.</p></div></div>', unsafe_allow_html=True)
packages = package_data.get("packages", [])
if packages:
    cols = st.columns(min(3, len(packages)))
    for i, package in enumerate(packages):
        with cols[i % len(cols)]:
            st.markdown('<div class="nx-package"><div class="nx-package-name">' + str(package.get("name", "Paket AI")) + '</div><div class="nx-package-value">' + str(package.get("display_value", "")) + '</div><div class="nx-package-tokens">' + f'{int(package.get("tokens", 0)):,}' + ' token AI</div><div class="nx-package-price">' + rupiah(package.get("total")) + '</div></div>', unsafe_allow_html=True)
            if customer and st.button("Beli paket", key="bw_buy_" + str(package.get("slug")), use_container_width=True):
                try:
                    order = api("/me/orders", "POST", {"package": package["slug"]}, headers={"Idempotency-Key": uuid.uuid4().hex})
                    st.session_state.bw_active_order = order
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
else:
    st.info("Belum ada paket saldo yang diaktifkan di panel reseller.")

custom = package_data.get("custom_amount")
if customer and custom:
    with st.expander("Isi saldo nominal bebas"):
        amount = st.number_input("Nominal (Rupiah)", min_value=int(custom.get("min", 1000)), max_value=int(custom.get("max", 1000000)), step=int(custom.get("step", 1000)))
        if st.button("Buat tagihan nominal bebas"):
            try:
                order = api("/me/orders", "POST", {"amount": int(amount)}, headers={"Idempotency-Key": uuid.uuid4().hex})
                st.session_state.bw_active_order = order
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

active_order = st.session_state.get("bw_active_order")
if customer and active_order and active_order.get("status") == "pending":
    st.divider()
    st.subheader("Tagihan QRIS #" + str(active_order.get("id")))
    st.metric("Total pembayaran", rupiah(active_order.get("total")))
    payment = active_order.get("payment") or {}
    if payment.get("qris_png_url"):
        st.image(payment["qris_png_url"], caption="Scan QRIS untuk membayar", width=260)
    elif payment.get("qris_svg"):
        st.markdown(payment["qris_svg"], unsafe_allow_html=True)
    if payment.get("fallback_url"):
        st.link_button("Buka halaman pembayaran", payment["fallback_url"])
    st.caption("Setelah membayar, tekan tombol cek status.")
    if st.button("Cek status pembayaran", type="primary"):
        try:
            updated = api("/me/orders/" + str(active_order["id"]))
            st.session_state.bw_active_order = updated
            if updated.get("status") == "paid":
                fresh = api("/me")
                st.session_state.bw_customer = fresh
                st.success("Pembayaran diterima. Saldo AI sudah diperbarui.")
            elif updated.get("status") != "pending":
                st.warning("Status tagihan: " + str(updated.get("status")))
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
elif customer and active_order and active_order.get("status") == "paid":
    st.success("Tagihan #" + str(active_order.get("id")) + " sudah lunas.")
    if st.button("Perbarui saldo"):
        st.session_state.bw_customer = api("/me")
        st.session_state.pop("bw_active_order", None)
        st.rerun()

if customer:
    try:
        customer = api("/me")
        st.session_state.bw_customer = customer
    except Exception as exc:
        st.warning("Data saldo belum dapat diperbarui: " + str(exc))
    balance = customer.get("balance", {})
    st.divider()
    st.subheader("Akun toko")
    c1, c2, c3 = st.columns(3)
    c1.metric("Saldo tersedia", balance.get("display", "—"))
    c2.metric("Token", f'{int(balance.get("tokens", 0)):,}')
    c3.metric("Email", "Terverifikasi" if customer.get("email_verified") else "Belum verifikasi")
    if not customer.get("email_verified"):
        with st.expander("Verifikasi email"):
            code = st.text_input("Kode 6 angka", max_chars=6)
            if st.button("Verifikasi"):
                try:
                    result = api("/auth/email/verify", "POST", {"code": code})
                    st.session_state.bw_customer = result
                    st.success("Email berhasil diverifikasi.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    st.divider()
    st.subheader("Kunci API AI")
    try:
        keys = api("/me/keys").get("keys", [])
        if st.button("Buat kunci API NEXUS", type="primary"):
            created = api("/me/keys", "POST", {"name": "NEXUS AI"})
            st.session_state.bw_api_key = created.get("secret", "")
            st.session_state.bw_api_key_id = created.get("id")
            st.rerun()
        if st.session_state.get("bw_api_key"):
            st.warning("Kunci lengkap hanya ditampilkan sekali. Salin dan simpan di tempat aman.")
            st.code(st.session_state.bw_api_key)
            st.download_button("Simpan kunci .txt", st.session_state.bw_api_key, file_name="nexus-ai-api-key.txt")
        if keys:
            st.dataframe([{"Nama": k.get("name"), "Kunci": k.get("masked"), "Token dipakai": k.get("tokens_used", 0), "Batas": k.get("token_limit")} for k in keys], use_container_width=True, hide_index=True)
    except Exception as exc:
        st.warning("Pengelolaan kunci API: " + str(exc))

    st.divider()
    st.subheader("Chat AI NEXUS")
    text_models = [m for m in models if m.get("kind", "text") == "text"]
    if not text_models:
        st.info("Belum ada model teks yang ditampilkan di etalase toko.")
    else:
        model_options = {str(m.get("name") or m["id"]): m["id"] for m in text_models}
        selected_name = st.selectbox("Model AI", list(model_options))
        prompt = st.chat_input("Tulis pesan ke NEXUS Store AI...")
        if prompt:
            api_key = st.session_state.get("bw_api_key")
            if not api_key:
                st.warning("Buat kunci API terlebih dahulu di bagian Kunci API AI, lalu kirim pesan lagi.")
            else:
                history = st.session_state.get("bw_chat_messages", [])
                history.append({"role": "user", "content": prompt})
                try:
                    response = requests.post(
                        str(store.get("ai_base_url")).rstrip("/") + "/chat/completions",
                        headers={"Authorization": "Bearer " + api_key, "Content-Type": "application/json"},
                        json={"model": model_options[selected_name], "messages": history[-16:], "temperature": 0.7},
                        timeout=90,
                    )
                    if not response.ok:
                        raise RuntimeError(response_error_text(response))
                    answer = response.json().get("choices", [{}])[0].get("message", {}).get("content", "")
                    if not answer:
                        raise RuntimeError("Model tidak mengirim jawaban.")
                    history.append({"role": "assistant", "content": str(answer)})
                    st.session_state.bw_chat_messages = history[-30:]
                    st.rerun()
                except Exception as exc:
                    st.error("Chat AI gagal: " + str(exc))
        for message in st.session_state.get("bw_chat_messages", [])[-20:]:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    st.divider()
    st.subheader("Riwayat transaksi")
    try:
        orders = api("/me/orders?limit=20&type=all").get("orders", [])
        if orders:
            st.dataframe([{"ID": o.get("id"), "Jenis": o.get("type"), "Status": o.get("status"), "Total": rupiah(o.get("total")), "Dibuat": o.get("created_at")} for o in orders], use_container_width=True, hide_index=True)
        else:
            st.caption("Belum ada transaksi.")
    except Exception as exc:
        st.warning("Riwayat transaksi belum tersedia: " + str(exc))

def response_error_text(response):
    try:
        payload = response.json()
        error = payload.get("error", {})
        return str(error.get("message") or "HTTP " + str(response.status_code))
    except Exception:
        return "HTTP " + str(response.status_code)

st.caption("NEXUS AI Store · Harga, saldo, dan pembayaran dihitung oleh server toko BangunWeb.")
