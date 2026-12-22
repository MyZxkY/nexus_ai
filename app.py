import base64
import json
import random
from datetime import datetime

import requests
import streamlit as st

st.set_page_config(
    page_title="NEXUS AI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODELS_URL = "https://openrouter.ai/api/v1/models"
APP_NAME = "NEXUS AI"

# ---------- STYLE ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root { color-scheme: dark; }
.stApp {
  background: radial-gradient(ellipse at 50% -18%, #28203d 0%, #111018 34%, #09090c 72%);
  color: #f4f2f8; font-family: 'DM Sans', sans-serif;
}
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { max-width: 980px; padding: 1.5rem 1.2rem 5rem; }
h1,h2,h3 { font-family: 'Manrope', sans-serif !important; letter-spacing: -.6px; }
.nx-top { display:flex; justify-content:space-between; align-items:center; padding:8px 0 18px;
  border-bottom:1px solid #292632; margin-bottom:38px; }
.nx-logo { font:800 19px 'Manrope',sans-serif; letter-spacing:3px; color:#fff; }
.nx-logo span { color:#b69aff; }
.nx-status { color:#a9a2b8; font-size:11px; letter-spacing:1.4px; }
.nx-hero { text-align:center; padding:24px 0 28px; }
.nx-mark { display:inline-flex; width:54px; height:54px; align-items:center; justify-content:center;
  border:1px solid #51406e; border-radius:18px; color:#e5d9ff; font-size:25px;
  background:linear-gradient(145deg,#302344,#17131f); box-shadow:0 0 40px #9b7be51c; }
.nx-hero h1 { font-size:clamp(31px,5vw,47px); font-weight:800; margin:16px 0 7px;
  background:linear-gradient(90deg,#fff,#d7c6ff); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.nx-hero p { color:#a49caf; font-size:14px; margin:0; }
.nx-chip { display:inline-block; border:1px solid #3a3348; color:#cfc2e8; background:#17141f;
  padding:6px 10px; border-radius:999px; font-size:11px; margin:4px; }
[data-testid="stChatMessage"] { background:#14131a; border:1px solid #2b2833; border-radius:17px; padding:16px; }
[data-testid="stChatInput"] { border:1px solid #49405b !important; border-radius:18px !important;
  background:#17151d !important; box-shadow:0 0 30px #a78bfa10; }
[data-testid="stChatInput"] textarea { color:#fff !important; }
.stButton button, .stDownloadButton button { border-radius:12px; border:1px solid #40384e;
  background:#1b1822; color:#f3effb; transition:.18s ease; }
.stButton button:hover, .stDownloadButton button:hover { border-color:#b69aff; background:#282136; color:white; }
[data-testid="stSidebar"] { background:#100f15; border-right:1px solid #2b2733; }
[data-testid="stSidebar"] * { color:#eeeaf5; }
[data-testid="stExpander"] { border:1px solid #302b39; border-radius:13px; background:#121118; }
div[data-testid="stAlert"] { border-radius:13px; }
small, .stCaption { color:#a49caf !important; }
@media(max-width:640px) {
 .block-container { padding: .8rem .85rem 4rem; }
 .nx-top { margin-bottom:22px; }
 .nx-hero { padding:15px 0 20px; }
}
</style>
""", unsafe_allow_html=True)

# ---------- SESSION ----------
defaults = {
    "messages": [],
    "mode": "AUTO",
    "temperature": 0.7,
    "selected_model_id": "openrouter/free",
    "selected_model_name": "NEXUS Smart Router",
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ---------- MODEL CATALOG ----------
@st.cache_data(ttl=600, show_spinner=False)
def get_free_models():
    try:
        response = requests.get(MODELS_URL, timeout=20)
        response.raise_for_status()
        result = []
        for item in response.json().get("data", []):
            pricing = item.get("pricing") or {}
            try:
                free = float(pricing.get("prompt", -1)) == 0 and float(pricing.get("completion", -1)) == 0
            except (TypeError, ValueError):
                free = False
            if free and item.get("id"):
                result.append({"id": item["id"], "name": item.get("name") or item["id"]})
        return sorted(result, key=lambda x: x["name"].lower())
    except requests.RequestException:
        return []

free_models = get_free_models()

def get_api_key():
    try:
        key = st.secrets.get("OPENROUTER_API_KEY", "")
    except Exception:
        key = ""
    if not key:
        raise RuntimeError("API key belum ditemukan. Tambahkan OPENROUTER_API_KEY di Streamlit Secrets.")
    return key

def error_message(response):
    try:
        payload = response.json()
        err = payload.get("error", {})
        if isinstance(err, dict):
            return str(err.get("message") or err)
        return str(err)
    except Exception:
        return response.text[:350] or f"HTTP {response.status_code}"

def ask_ai(api_key, model, messages, temperature=0.7):
    payload = {
        "model": model,
        "messages": messages,
        "temperature": float(temperature),
    }
    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "X-Title": APP_NAME,
            "HTTP-Referer": "https://nexusai.streamlit.app",
        },
        json=payload,
        timeout=120,
    )
    if not response.ok:
        detail = error_message(response)
        if response.status_code == 402:
            raise RuntimeError("Provider menolak permintaan karena saldo/biaya model tidak mencukupi (402). Coba AUTO atau model gratis lain.")
        if response.status_code == 429:
            raise RuntimeError("Permintaan sedang dibatasi (429). Tunggu sebentar lalu coba lagi.")
        if response.status_code in (401, 403):
            raise RuntimeError("API key ditolak atau izin akses tidak cukup. Periksa Streamlit Secrets.")
        raise RuntimeError(f"OpenRouter ({response.status_code}): {detail[:500]}")
    data = response.json()
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("Model tidak mengirim jawaban. Coba model lain.")
    content = choices[0].get("message", {}).get("content", "")
    if isinstance(content, list):
        content = "\n".join(str(x.get("text", x)) if isinstance(x, dict) else str(x) for x in content)
    if not content:
        content = "Model mengirim jawaban kosong. Coba ulangi."
    return data.get("model", model), str(content)

def detect_task(prompt):
    p = prompt.lower()
    if any(x in p for x in ["kode", "coding", "python", "javascript", "program", "website", "bug", "html"]):
        return "CODING", "Bertindak sebagai ahli pemrograman. Berikan solusi teknis yang benar, aman, dan bertahap."
    if any(x in p for x in ["riset", "research", "analisis", "bandingkan", "sejarah", "teori"]):
        return "ANALYSIS", "Berikan analisis terstruktur. Bedakan fakta, asumsi, dan hal yang belum pasti."
    if any(x in p for x in ["ide", "cerita", "desain", "konten", "nama", "kreatif", "caption"]):
        return "CREATIVE", "Gunakan pendekatan kreatif, jelas, dan relevan dengan permintaan."
    return "GENERAL", "Jawab secara cerdas, akurat, dan mudah dipahami."

def text_from_upload(upload):
    name = upload.name.lower()
    raw = upload.getvalue()
    if name.endswith((".txt", ".md", ".csv", ".json", ".py", ".html", ".css", ".js")):
        return raw.decode("utf-8", errors="replace")[:30000]
    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
            import io
            reader = PdfReader(io.BytesIO(raw))
            return "\n".join(page.extract_text() or "" for page in reader.pages)[:30000]
        except Exception as exc:
            raise RuntimeError(f"PDF belum bisa dibaca: {exc}. Pastikan pypdf ada di requirements.txt.")
    if name.endswith(".docx"):
        try:
            from docx import Document
            import io
            doc = Document(io.BytesIO(raw))
            return "\n".join(p.text for p in doc.paragraphs)[:30000]
        except Exception as exc:
            raise RuntimeError(f"DOCX belum bisa dibaca: {exc}. Pastikan python-docx ada di requirements.txt.")
    raise RuntimeError("Format file belum didukung. Gunakan TXT, MD, CSV, JSON, PDF, DOCX, PY, HTML, CSS, atau JS.")

# ---------- SIDEBAR ----------
with st.sidebar:
    st.markdown("## ✦ NEXUS")
    st.caption("YOUR AI WORKSPACE")
    st.divider()
    st.markdown("**MODE**")
    mode = st.radio("Mode operasi", ["AUTO", "TEAM"], horizontal=True,
                    index=0 if st.session_state.mode == "AUTO" else 1,
                    label_visibility="collapsed")
    st.session_state.mode = mode
    st.divider()
    st.markdown("**MODEL**")
    model_options = [{"id": "openrouter/free", "name": "NEXUS Smart Router"}] + free_models
    ids = [x["id"] for x in model_options]
    if st.session_state.selected_model_id not in ids:
        st.session_state.selected_model_id = "openrouter/free"
    current_index = ids.index(st.session_state.selected_model_id)
    chosen = st.selectbox("Pilih model", model_options, index=current_index,
                          format_func=lambda x: x["name"])
    st.session_state.selected_model_id = chosen["id"]
    st.session_state.selected_model_name = chosen["name"]
    st.caption(f"{len(free_models)} model gratis terdeteksi")
    if st.button("↻ Refresh daftar model", use_container_width=True):
        get_free_models.clear()
        st.rerun()
    st.divider()
    st.markdown("**PENGATURAN**")
    st.session_state.temperature = st.slider("Kreativitas", 0.0, 1.5,
                                               float(st.session_state.temperature), 0.1)
    st.caption("Nilai lebih tinggi membuat jawaban lebih variatif.")
    if st.button("＋ Chat baru", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    if st.button("Hapus seluruh chat ini", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.divider()
    st.caption("NEXUS AI · Built with OpenRouter")

# ---------- HEADER ----------
st.markdown("""
<div class="nx-top">
  <div class="nx-logo">NEXUS<span>.</span></div>
  <div class="nx-status">● READY TO THINK</div>
</div>
<div class="nx-hero">
  <div class="nx-mark">✦</div>
  <h1>Intelligence, unified.</h1>
  <p>Satu ruang untuk bertanya, berpikir, membuat, dan menemukan.</p>
  <div style="margin-top:14px">
    <span class="nx-chip">MULTI-MODEL</span>
    <span class="nx-chip">SMART ROUTING</span>
    <span class="nx-chip">TEAM MODE</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ---------- FILE ATTACHMENT ----------
with st.expander("＋ Lampirkan dokumen untuk dianalisis", expanded=False):
    uploaded = st.file_uploader(
        "Pilih dokumen",
        type=["txt", "md", "csv", "json", "pdf", "docx", "py", "html", "css", "js"],
        help="Dokumen teks, PDF, DOCX, dan file kode. Maksimal 200 MB mengikuti batas Streamlit.",
        key="nexus_upload",
    )
    if uploaded:
        st.success(f"File siap: {uploaded.name}")

# ---------- EMPTY STATE / HISTORY ----------
if not st.session_state.messages:
    st.markdown("<p style='text-align:center;color:#928a9f;font-size:12px;letter-spacing:1.5px'>WHAT WOULD YOU LIKE TO EXPLORE?</p>", unsafe_allow_html=True)
    cols = st.columns(2)
    ideas = [
        "Bantu aku membuat website modern",
        "Jelaskan topik sulit dengan sederhana",
        "Buat ide konten video yang menarik",
        "Analisis dan bandingkan dua pilihan",
    ]
    for i, idea in enumerate(ideas):
        if cols[i % 2].button(idea, use_container_width=True, key=f"idea_{i}"):
            st.session_state.pending_prompt = idea
            st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("model"):
            st.caption(f"✦ {msg['model']}")

# ---------- CHAT ----------
prompt = st.chat_input("Tulis pesan untuk NEXUS...")
if not prompt and st.session_state.get("pending_prompt"):
    prompt = st.session_state.pop("pending_prompt")

if prompt:
    attachment_text = ""
    if uploaded:
        try:
            attachment_text = text_from_upload(uploaded)
            if not attachment_text.strip():
                attachment_text = "[File terlampir, tetapi tidak ada teks yang dapat diekstrak.]"
        except Exception as exc:
            st.error(str(exc))
            st.stop()
        prompt = f"{prompt}\n\n[Isi file: {uploaded.name}]\n{attachment_text}"

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt if len(prompt) < 5000 else prompt[:5000] + "\n\n[Isi file dipersingkat pada tampilan.]")

    answer = ""
    used_model = ""
    try:
        api_key = get_api_key()
        task, instruction = detect_task(prompt)
        history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[-11:]]
        with st.chat_message("assistant"):
            if st.session_state.mode == "AUTO":
                st.caption(f"✦ AUTO INTELLIGENCE · {task}")
                request_messages = [{"role": "system", "content": instruction}] + history
                with st.spinner("NEXUS sedang berpikir..."):
                    used_model, answer = ask_ai(
                        api_key, st.session_state.selected_model_id,
                        request_messages, st.session_state.temperature
                    )
                st.markdown(answer)
                st.caption(f"Powered by {used_model}")
            else:
                st.caption("✦ MULTI-AGENT COLLABORATION")
                if len(free_models) < 2:
                    raise RuntimeError("Belum cukup model gratis terdeteksi untuk TEAM. Gunakan AUTO.")
                team = random.sample(free_models, min(3, len(free_models)))
                results, failures = [], []
                for i, item in enumerate(team):
                    try:
                        with st.spinner(f"Agent {i+1} sedang menganalisis..."):
                            model, result = ask_ai(
                                api_key, item["id"],
                                [{"role": "system", "content": "Jawab mandiri, akurat, dan jelas."}] + history,
                                st.session_state.temperature,
                            )
                        results.append((model, result))
                        with st.expander(f"Agent {i+1} · {model}", expanded=(i == 0)):
                            st.markdown(result)
                    except Exception as exc:
                        failures.append(str(exc)[:180])
                if not results:
                    raise RuntimeError("Semua agent gagal. Coba AUTO atau refresh daftar model.")
                if failures:
                    st.warning(f"{len(failures)} agent gagal. NEXUS melanjutkan dengan hasil yang tersedia.")
                combined = "\n\n".join(f"Agent {i+1} ({m}):\n{r}" for i, (m, r) in enumerate(results))
                with st.spinner("NEXUS menyatukan hasil..."):
                    try:
                        used_model, answer = ask_ai(
                            api_key, "openrouter/free",
                            [{"role": "system", "content": "Kamu adalah NEXUS. Bandingkan jawaban agent, cari kesamaan dan perbedaan, periksa inkonsistensi, lalu buat sintesis yang jelas. Jangan mengarang fakta."},
                             {"role": "user", "content": combined}],
                            st.session_state.temperature,
                        )
                    except Exception:
                        answer = "### Ringkasan hasil TEAM\n\n" + combined
                        used_model = "Team synthesis fallback"
                st.divider()
                st.markdown("### ✦ NEXUS synthesis")
                st.markdown(answer)
                st.caption(f"{len(results)} agent berhasil")
        st.session_state.messages.append({"role": "assistant", "content": answer, "model": used_model})
    except Exception as exc:
        error = str(exc)
        st.error(f"NEXUS: {error}")
        st.session_state.messages.append({"role": "assistant", "content": f"**Terjadi kendala:** {error}", "model": ""})

# ---------- EXPORT ----------
if st.session_state.messages:
    export_data = {
        "app": "NEXUS AI",
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "messages": st.session_state.messages,
    }
    st.download_button(
        "↓ Ekspor percakapan (.json)",
        data=json.dumps(export_data, ensure_ascii=False, indent=2),
        file_name="nexus-chat.json",
        mime="application/json",
    )
