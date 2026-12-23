"""BangunWeb store UI embedded inside the unified NEXUS app."""
import os
import uuid
import requests
import streamlit as st


def render_store():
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
    SECRET_KEY = secret("BANGUNWEB_TOKO_SECRET_KEY")
    TIMEOUT = 20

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
        # Login/register are server-side auth calls: BangunWeb requires sk_live_ + trusted client IP.
        server_auth = path in ("/auth/login", "/auth/register")
        request_key = SECRET_KEY if server_auth else PUBLIC_KEY
        if server_auth and not SECRET_KEY:
            raise RuntimeError("Kunci rahasia toko belum dipasang. Tambahkan BANGUNWEB_TOKO_SECRET_KEY = \"sk_live_...\" di Streamlit Secrets.")
        h = {"X-Toko-Key": request_key, "X-Mitra-Kit-Version": "NEXUS-AI/Store-1.0", "Accept": "application/json"}
        if server_auth:
            try:
                client_ip = str(st.context.ip or "").strip()
            except Exception:
                client_ip = ""
            if not client_ip:
                raise RuntimeError("IP pengunjung tidak terdeteksi oleh server. Login aman belum bisa diproses dari hosting ini.")
            h["X-Client-IP"] = client_ip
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
        # Login/register are server-side auth calls: BangunWeb requires sk_live_ + trusted client IP.
        server_auth = path in ("/auth/login", "/auth/register")
        request_key = SECRET_KEY if server_auth else PUBLIC_KEY
        if server_auth and not SECRET_KEY:
            raise RuntimeError("Kunci rahasia toko belum dipasang. Tambahkan BANGUNWEB_TOKO_SECRET_KEY = \"sk_live_...\" di Streamlit Secrets.")
        h = {"X-Toko-Key": request_key, "X-Mitra-Kit-Version": "NEXUS-AI/Store-1.0", "Accept": "application/json"}
        if server_auth:
            try:
                client_ip = str(st.context.ip or "").strip()
            except Exception:
                client_ip = ""
            if not client_ip:
                raise RuntimeError("IP pengunjung tidak terdeteksi oleh server. Login aman belum bisa diproses dari hosting ini.")
            h["X-Client-IP"] = client_ip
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
    
    if not API_URL or not PUBLIC_KEY:
        st.error("Toko belum tersambung ke akun reseller BangunWeb.")
        st.markdown("Tambahkan dua nilai dari panel mitra → **Saluran → Website sendiri** ke Streamlit Secrets:")
        st.code('BANGUNWEB_TOKO_API_URL = "https://alamat-toko-kamu"\\nBANGUNWEB_TOKO_PUBLISHABLE_KEY = "pk_live_..."\\nBANGUNWEB_TOKO_SECRET_KEY = "sk_live_..."')
        st.warning("Kunci sk_live_ hanya disimpan di Streamlit Secrets sebagai BANGUNWEB_TOKO_SECRET_KEY; jangan pernah ditampilkan atau ditaruh di kode publik.")
        return
    
    try:
        store = api("/store", customer=False)
        package_data = api("/packages", customer=False)
        model_data = api("/models", customer=False)
        models = model_data.get("models", [])
    except Exception as exc:
        st.error("Tidak dapat memuat toko: " + str(exc))
        st.info("Fitur NEXUS AI tetap bisa dipakai. Periksa URL toko dan publishable key di Streamlit Secrets, lalu coba buka tab Store lagi.")
        return
    
    store_name = store.get("name") or "NEXUS Store"
    st.caption("Terhubung ke toko: **" + store_name + "**")
    customer = st.session_state.get("bw_customer")
    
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
    
