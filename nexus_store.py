"""BangunWeb store UI embedded inside the unified NEXUS app."""
import os
import ipaddress
import uuid
import secrets
import hmac
import time
import hashlib
import base64
from urllib.parse import urlencode, urlparse
import requests
import streamlit as st
import extra_streamlit_components as stx
from datetime import datetime, timedelta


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
    # Accept either the store origin or a pasted API base URL from the partner panel.
    for suffix in ("/toko/v1", "/v1"):
        if API_URL.lower().endswith(suffix):
            API_URL = API_URL[:-len(suffix)].rstrip("/")
    PUBLIC_KEY = secret("BANGUNWEB_TOKO_PUBLISHABLE_KEY")
    SECRET_KEY = secret("BANGUNWEB_TOKO_SECRET_KEY")
    CONNECT_TIMEOUT = 8
    READ_TIMEOUT = 45
    # Persist only the rotating refresh token in a secure browser cookie.
    cookie_manager = stx.CookieManager(key="nexus_bw_cookie_manager")
    refresh_cookie_name = "nexus_bw_store_refresh_v1"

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
        # Customer endpoints use publishable key + customer bearer token.
        # Secret keys are reserved for explicitly server-only auth operations.
        server_auth = path in ("/auth/login", "/auth/register")
        request_key = SECRET_KEY if server_auth else PUBLIC_KEY
        if server_auth and not SECRET_KEY:
            raise RuntimeError("Kunci rahasia toko belum terbaca. Pastikan BANGUNWEB_TOKO_SECRET_KEY berisi sk_live_ dari panel mitra, di level utama Streamlit Secrets, lalu Save dan Reboot.")
        if server_auth and not SECRET_KEY.startswith("sk_live_"):
            raise RuntimeError("BANGUNWEB_TOKO_SECRET_KEY harus berupa kunci rahasia sk_live_ dari toko yang sama. Jangan gunakan pk_live_ atau BANGUNWEB_API_KEY.")
        h = {"X-Toko-Key": request_key, "X-Mitra-Kit-Version": "NEXUS-AI/Store-1.0", "Accept": "application/json"}
        if server_auth or customer or path == "/auth/exchange":
            # Requests originate from the NEXUS server; identify its registered site origin.
            return_to = secret("BANGUNWEB_TOKO_GOOGLE_RETURN_URL", "https://nexus-aifree.streamlit.app/")
            parsed_origin = urlparse(return_to)
            if parsed_origin.scheme and parsed_origin.netloc:
                h["Origin"] = parsed_origin.scheme + "://" + parsed_origin.netloc
        if server_auth:
            # Prefer Streamlit's connection IP; fall back to forwarding headers
            # supplied by the hosting reverse proxy (never send the whole chain).
            candidates = []
            try:
                candidates.append(str(st.context.ip or "").strip())
            except Exception:
                pass
            try:
                proxy_headers = st.context.headers
                for header_name in ("X-Forwarded-For", "X-Real-IP", "CF-Connecting-IP"):
                    raw_value = str(proxy_headers.get(header_name, "") or "").strip()
                    if raw_value:
                        candidates.append(raw_value.split(",")[0].strip())
            except Exception:
                pass
            client_ip = ""
            for candidate in candidates:
                try:
                    parsed_ip = ipaddress.ip_address(candidate)
                    if not (parsed_ip.is_unspecified or parsed_ip.is_multicast):
                        client_ip = str(parsed_ip)
                        break
                except ValueError:
                    continue
            if not client_ip:
                raise RuntimeError("IP pengunjung tidak tersedia dari Streamlit maupun header proxy hosting. Login aman belum bisa diproses; hosting perlu meneruskan X-Forwarded-For.")
            h["X-Client-IP"] = client_ip
        if customer and st.session_state.get("bw_access"):
            h["Authorization"] = "Bearer " + st.session_state.bw_access
        if headers:
            h.update(headers)
        # Public catalogue endpoints can be briefly slow; retry safe GETs once.
        attempts = 2 if method.upper() == "GET" else 1
        response = None
        for attempt in range(attempts):
            try:
                response = requests.request(
                    method, API_URL + "/toko/v1" + path,
                    json=body, headers=h,
                    timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
                )
                break
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
                if attempt + 1 >= attempts:
                    raise RuntimeError(
                        "Server toko BangunWeb terlalu lambat atau sedang tidak merespons "
                        f"(endpoint {path}, batas baca {READ_TIMEOUT} detik). "
                        "Coba buka Store lagi beberapa saat."
                    )
                time.sleep(1.2)
        if response.status_code == 401 and customer and st.session_state.get("bw_refresh"):
            refreshed = requests.post(API_URL + "/toko/v1/auth/refresh", json={"refresh_token": st.session_state.bw_refresh}, headers={"X-Toko-Key": PUBLIC_KEY, "X-Mitra-Kit-Version": "NEXUS-AI/Store-1.0"}, timeout=(CONNECT_TIMEOUT, READ_TIMEOUT))
            if refreshed.ok:
                data = refreshed.json()
                st.session_state.bw_access = data["access_token"]
                st.session_state.bw_refresh = data["refresh_token"]
                st.session_state.bw_customer = data["customer"]
                h["Authorization"] = "Bearer " + data["access_token"]
                response = requests.request(
                    method, API_URL + "/toko/v1" + path,
                    json=body, headers=h,
                    timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
                )
        if response.status_code == 204:
            return {}
        try:
            data = response.json()
        except ValueError:
            data = {}
        if not response.ok:
            error = data.get("error", {}) if isinstance(data, dict) else {}
            message = str(error.get("message") or "Permintaan toko gagal.")
            code = str(error.get("code") or error.get("type") or "unknown")
            auth_mode = "secret" if server_auth and request_key.startswith("sk_live_") else ("public" if request_key.startswith("pk_") else "unknown")
            raise RuntimeError(f"{message} [HTTP {response.status_code}; kode={code}; auth={auth_mode}; endpoint={path}]")
        return data

    def save_session(data):
        st.session_state.bw_access = data["access_token"]
        st.session_state.bw_refresh = data["refresh_token"]
        st.session_state.bw_customer = data["customer"]
        refresh_token = str(data.get("refresh_token") or "")
        if refresh_token:
            cookie_manager.set(
                refresh_cookie_name,
                refresh_token,
                key="nexus_bw_refresh_cookie_set",
                expires_at=datetime.utcnow() + timedelta(days=30),
                path="/",
                same_site="lax",
            )

    # Streamlit creates a new session after a hard browser refresh. Restore the
    # Store customer session from the browser-held refresh token before rendering.
    if not st.session_state.get("bw_access"):
        try:
            saved_refresh = cookie_manager.get(refresh_cookie_name)
            if saved_refresh:
                restored = requests.post(
                    API_URL + "/toko/v1/auth/refresh",
                    json={"refresh_token": saved_refresh},
                    headers={
                        "X-Toko-Key": PUBLIC_KEY,
                        "X-Mitra-Kit-Version": "NEXUS-AI/Store-1.0",
                        "Origin": urlparse(secret("BANGUNWEB_TOKO_GOOGLE_RETURN_URL", "https://nexus-aifree.streamlit.app/")).scheme + "://" + urlparse(secret("BANGUNWEB_TOKO_GOOGLE_RETURN_URL", "https://nexus-aifree.streamlit.app/")).netloc,
                    },
                    timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
                )
                if restored.ok:
                    save_session(restored.json())
                elif restored.status_code in (400, 401, 403):
                    cookie_manager.delete(refresh_cookie_name, key="nexus_bw_refresh_cookie_clear")
        except Exception:
            # A temporary network issue must not destroy a still-valid saved cookie.
            pass

    def rupiah(value):
        return "Rp" + f"{int(value or 0):,}".replace(",", ".")

    # Store-specific premium styling; scoped classes avoid changing the AI workspace.
    st.markdown("""
    <style>
    .nx-store-hero{position:relative;overflow:hidden;margin:8px 0 24px;padding:clamp(24px,4vw,40px);border:1px solid rgba(113,229,238,.25);border-radius:24px;background:radial-gradient(circle at 88% 15%,rgba(113,229,238,.17),transparent 28%),linear-gradient(125deg,#14283a,#17172c 62%,#101b29);box-shadow:0 20px 55px rgba(0,0,0,.22)}
    .nx-store-hero:after{content:"◈";position:absolute;right:5%;top:-22px;font-size:clamp(100px,18vw,190px);color:#b9f8ff;opacity:.055;pointer-events:none}
    .nx-store-hero small{color:#8ceaf0;font-size:10px;font-weight:800;letter-spacing:2px}
    .nx-store-hero h1{position:relative;z-index:1;margin:15px 0 10px;font:700 clamp(32px,5vw,54px)/1.05 'Space Grotesk',sans-serif;letter-spacing:-.055em;color:#f5f9ff}
    .nx-store-hero h1 span{background:linear-gradient(90deg,#8debf1,#b4a6ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
    .nx-store-hero p{position:relative;z-index:1;max-width:650px;color:#b5c5d7;font-size:13px;line-height:1.8}
    .nx-hero-tags{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
    .nx-hero-tags span{padding:7px 11px;border:1px solid rgba(113,229,238,.22);border-radius:999px;background:rgba(7,20,32,.4);color:#c6edf2;font-size:9px;font-weight:750;letter-spacing:.8px}
    .nx-section-head{display:flex;align-items:center;justify-content:space-between;margin:22px 0 13px;padding-bottom:12px;border-bottom:1px solid rgba(142,169,202,.15)}
    .nx-section-head h2{margin:0!important;color:#f2f7ff;font:650 21px 'Space Grotesk',sans-serif}
    .nx-section-head p{margin:5px 0 0;color:#9eafc4;font-size:12px}
    .nx-package{position:relative;min-height:190px;margin:4px 0 10px;padding:20px;border:1px solid rgba(139,165,197,.2);border-radius:18px;background:linear-gradient(155deg,rgba(22,34,51,.98),rgba(12,20,32,.98));box-shadow:0 12px 30px rgba(0,0,0,.16);transition:transform .18s ease,border-color .18s ease}
    .nx-package:hover{transform:translateY(-3px);border-color:rgba(113,229,238,.55)}
    .nx-package-name{color:#b6c7db;font-size:11px;font-weight:800;letter-spacing:1.3px;text-transform:uppercase}
    .nx-package-value{margin:13px 0 5px;color:#f4f8ff;font:700 clamp(25px,3vw,34px)/1.1 'Space Grotesk',sans-serif;letter-spacing:-1px}
    .nx-package-tokens{color:#8fe5ec;font-size:12px;font-weight:650}
    .nx-package-price{margin-top:15px;padding-top:12px;border-top:1px solid rgba(142,169,202,.14);color:#e9f1fc;font-size:17px;font-weight:750}
    @media(max-width:700px){.nx-store-hero{margin:4px 0 18px;padding:23px 18px;border-radius:19px}.nx-store-hero h1{font-size:34px}.nx-store-hero p{font-size:12px}.nx-package{min-height:0;padding:17px}.nx-section-head h2{font-size:18px}}
    @media(prefers-reduced-motion:reduce){.nx-package{transition:none}.nx-package:hover{transform:none}}
    </style>
    """, unsafe_allow_html=True)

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
    # OAuth state is self-contained and authenticated by the server-only store
    # secret, so the callback survives Streamlit's new session after redirect.
    # PKCE verifier is deterministically derived and never placed in the URL.
    callback_code = str(st.query_params.get("code", "") or "")
    callback_state = str(st.query_params.get("state", "") or "")
    callback_error = str(st.query_params.get("error", "") or "")

    def oauth_verifier(state):
        raw = base64.urlsafe_b64decode(state + "=" * (-len(state) % 4))
        if len(raw) != 32:
            raise RuntimeError("State login Google tidak valid.")
        issued_at = int.from_bytes(raw[:8], "big")
        if issued_at > int(time.time()) + 30 or int(time.time()) - issued_at > 600:
            raise RuntimeError("Sesi login Google kedaluwarsa. Silakan coba lagi.")
        digest = hmac.new(SECRET_KEY.encode("utf-8"), b"NEXUS-BW-PKCE:" + state.encode("ascii"), hashlib.sha256).digest()
        return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")

    if callback_code or callback_state or callback_error:
        try:
            if callback_error:
                raise RuntimeError("Masuk Google gagal: " + callback_error.replace("_", " "))
            if not callback_code or not callback_state or not SECRET_KEY or not SECRET_KEY.startswith("sk_live_"):
                raise RuntimeError("Callback login Google tidak lengkap atau kunci rahasia toko belum tersedia.")
            verifier = oauth_verifier(callback_state)
            oauth_session = api("/auth/exchange", "POST", {"code": callback_code, "code_verifier": verifier}, customer=False)
            nexus_user = st.session_state.get("authenticated_user") or {}
            nexus_email = str((nexus_user.get("email") or nexus_user.get("username") or "") if isinstance(nexus_user, dict) else "").strip().lower()
            store_email = str((oauth_session.get("customer") or {}).get("email", "")).strip().lower()
            if not nexus_email or not store_email or not hmac.compare_digest(nexus_email, store_email):
                raise RuntimeError("Email Google Store harus sama dengan email Google yang dipakai masuk ke NEXUS.")
            save_session(oauth_session)
            st.query_params.clear()
            st.rerun()
        except Exception as exc:
            st.query_params.clear()
            st.error(str(exc))

    customer = st.session_state.get("bw_customer")
    
    if not customer:
        login_tab, register_tab = st.tabs(["Masuk", "Daftar"])
        with login_tab:
            if True:  # Always show Google option; panel may return stale feature metadata.
                if not SECRET_KEY or not SECRET_KEY.startswith("sk_live_"):
                    st.error("Login Google membutuhkan BANGUNWEB_TOKO_SECRET_KEY yang valid di Streamlit Secrets.")
                else:
                    issued = int(time.time()).to_bytes(8, "big") + secrets.token_bytes(24)
                    oauth_state = base64.urlsafe_b64encode(issued).decode("ascii").rstrip("=")
                    verifier = oauth_verifier(oauth_state)
                    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).decode("ascii").rstrip("=")
                    return_to = secret("BANGUNWEB_TOKO_GOOGLE_RETURN_URL", "https://nexus-aifree.streamlit.app/")
                    google_params = urlencode({
                        "key": PUBLIC_KEY,
                        "return_to": return_to,
                        "code_challenge": challenge,
                        "code_challenge_method": "S256",
                        "state": oauth_state,
                    })
                    st.link_button("Masuk dengan Google", API_URL + "/toko/v1/auth/google?" + google_params, type="primary", use_container_width=True)
                    st.caption("Login Google resmi BangunWeb · PKCE S256")
                    st.divider()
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
    
