import io
import json
import os
from datetime import datetime

import pandas as pd
import requests
import streamlit as st

from nexus_core import WorkspaceStore, safe_calculate

APP_NAME = "NEXUS AI"
API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODELS_URL = "https://openrouter.ai/api/v1/models"
REQUEST_TIMEOUT = 90
MAX_FILE_CHARS = 25000
MAX_PROMPT_CHARS = 20000
MAX_HISTORY_MESSAGES = 12
WORKSPACE = WorkspaceStore()
MEMORY_STORE = WORKSPACE

st.set_page_config(page_title=APP_NAME, page_icon="✦", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
.stApp{background:radial-gradient(ellipse at 50% -18%,#28203d 0%,#111018 38%,#09090c 75%);color:#f4f2f8;font-family:'DM Sans',sans-serif}
header[data-testid="stHeader"]{background:transparent}
#MainMenu,footer{visibility:hidden}
.block-container{max-width:980px;padding:1.5rem 1.1rem 5rem}
h1,h2,h3{font-family:'Manrope',sans-serif!important}
.nx-top{display:flex;justify-content:space-between;align-items:center;padding:8px 0 18px;border-bottom:1px solid #292632;margin-bottom:32px}
.nx-logo{font:800 19px 'Manrope';letter-spacing:3px;color:#fff}
.nx-logo span{color:#b69aff}
.nx-status{color:#a9a2b8;font-size:11px;letter-spacing:1.2px}
.nx-hero{text-align:center;padding:20px 0 26px}
.nx-mark{display:inline-flex;width:54px;height:54px;align-items:center;justify-content:center;border:1px solid #51406e;border-radius:18px;color:#e5d9ff;font-size:25px;background:linear-gradient(145deg,#302344,#17131f)}
.nx-hero h1{font-size:clamp(31px,5vw,47px);font-weight:800;margin:15px 0 7px;background:linear-gradient(90deg,#fff,#d7c6ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.nx-hero p{color:#a49caf;font-size:14px}
.nx-chip{display:inline-block;border:1px solid #3a3348;color:#cfc2e8;background:#17141f;padding:6px 10px;border-radius:999px;font-size:11px;margin:4px}
[data-testid="stChatMessage"]{background:#14131a;border:1px solid #2b2833;border-radius:16px;padding:15px}
[data-testid="stChatInput"]{border:1px solid #49405b!important;border-radius:17px!important;background:#17151d!important}
.stButton button,.stDownloadButton button{border-radius:12px;border:1px solid #40384e;background:#1b1822;color:#f3effb}
.stButton button:hover,.stDownloadButton button:hover{border-color:#b69aff;background:#282136;color:white}
[data-testid="stSidebar"]{background:#100f15;border-right:1px solid #2b2733}
[data-testid="stSidebar"] *{color:#eeeaf5}
@media(max-width:640px){.block-container{padding:.8rem .8rem 4rem}.nx-top{margin-bottom:20px}}
</style>
""", unsafe_allow_html=True)

# Session state
for key, value in {
    "messages": [],
    "mode": "AUTO",
    "temperature": 0.7,
    "model_id": "openrouter/free",
}.items():
    if key not in st.session_state:
        st.session_state[key] = value

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = WORKSPACE.create_conversation()
    st.session_state.messages = []

def get_api_key():
    """Read key from Streamlit Secrets first, then environment variable."""
    key = ""
    try:
        key = st.secrets.get("OPENROUTER_API_KEY", "")
    except Exception:
        pass
    key = key or os.getenv("OPENROUTER_API_KEY", "")
    if not key:
        raise RuntimeError(
            "API key belum ditemukan. Tambahkan OPENROUTER_API_KEY di "
            "Streamlit Secrets atau environment variable."
        )
    return key.strip()

@st.cache_data(ttl=900, show_spinner=False)
def get_free_models():
    """Return models whose prompt and completion prices are both zero."""
    try:
        response = requests.get(MODELS_URL, timeout=20)
        response.raise_for_status()
        models = []
        for item in response.json().get("data", []):
            pricing = item.get("pricing") or {}
            try:
                is_free = (
                    float(pricing.get("prompt", -1)) == 0
                    and float(pricing.get("completion", -1)) == 0
                )
            except (TypeError, ValueError):
                is_free = False
            if is_free and item.get("id"):
                models.append({
                    "id": item["id"],
                    "name": item.get("name") or item["id"],
                })
        return sorted(models, key=lambda x: x["name"].lower())
    except (requests.RequestException, ValueError):
        return []

def response_error(response):
    try:
        payload = response.json()
        err = payload.get("error", {})
        if isinstance(err, dict):
            return str(err.get("message") or err)
        return str(err)
    except (ValueError, AttributeError):
        return response.text[:300]

def ask_ai(api_key, model, messages, temperature):
    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "X-Title": APP_NAME,
        },
        json={
            "model": model,
            "messages": messages,
            "temperature": float(temperature),
        },
        timeout=REQUEST_TIMEOUT,
    )
    if not response.ok:
        detail = response_error(response)
        if response.status_code == 402:
            raise RuntimeError("Provider menolak permintaan (402). Pastikan model benar-benar gratis.")
        if response.status_code == 429:
            raise RuntimeError("Batas permintaan tercapai (429). Tunggu sebentar lalu coba lagi.")
        if response.status_code in (401, 403):
            raise RuntimeError("API key ditolak atau tidak memiliki izin. Periksa OpenRouter Secrets.")
        raise RuntimeError(f"OpenRouter ({response.status_code}): {detail[:350]}")

    data = response.json()
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("Model tidak mengirim jawaban. Coba model lain.")
    content = choices[0].get("message", {}).get("content", "")
    if isinstance(content, list):
        content = "\n".join(
            str(part.get("text", part)) if isinstance(part, dict) else str(part)
            for part in content
        )
    if not str(content).strip():
        raise RuntimeError("Model mengirim jawaban kosong.")
    return data.get("model", model), str(content)


def ask_ai_with_fallback(api_key, preferred_model, messages, temperature, available_models):
    """Try the selected model, then a few free alternatives for transient/model errors."""
    candidates = [preferred_model]
    candidates.extend(
        item["id"] for item in available_models
        if item.get("id") and item["id"] not in candidates
    )
    last_error = None
    for model_id in candidates[:4]:
        try:
            return ask_ai(api_key, model_id, messages, temperature)
        except (RuntimeError, requests.RequestException) as exc:
            last_error = exc
            message = str(exc).lower()
            if any(token in message for token in ("api key", "401", "403", "402")):
                raise
    raise RuntimeError(
        "Model utama dan model cadangan gagal. " + str(last_error or "Coba lagi nanti.")
    )

def detect_task(prompt):
    p = prompt.lower()
    if any(word in p for word in ("kode", "coding", "python", "javascript", "program", "website", "bug", "html")):
        return "CODING", "Kamu ahli software engineering. Berikan kode yang aman, benar, dan dapat dijalankan. Jelaskan perubahan penting."
    if any(word in p for word in ("riset", "research", "analisis", "bandingkan", "evaluasi", "data")):
        return "ANALYSIS", "Analisis secara terstruktur. Pisahkan fakta, asumsi, risiko, dan hal yang belum diketahui."
    if any(word in p for word in ("ide", "cerita", "desain", "konten", "nama", "kreatif")):
        return "CREATIVE", "Berikan gagasan kreatif yang orisinal, relevan, dan praktis."
    return "GENERAL", "Jawab dengan akurat, jelas, langsung, dan mudah dipahami."

def extract_upload(upload):
    raw = upload.getvalue()
    name = upload.name.lower()
    if name.endswith((".txt", ".md", ".csv", ".json", ".py", ".html", ".css", ".js")):
        return raw.decode("utf-8", errors="replace")[:MAX_FILE_CHARS]
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(raw))
        return "\n".join(page.extract_text() or "" for page in reader.pages)[:MAX_FILE_CHARS]
    if name.endswith(".docx"):
        from docx import Document
        doc = Document(io.BytesIO(raw))
        return "\n".join(p.text for p in doc.paragraphs)[:MAX_FILE_CHARS]
    raise RuntimeError("Format tidak didukung. Gunakan TXT, MD, CSV, JSON, PDF, DOCX, PY, HTML, CSS, atau JS.")

def build_history():
    return [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages[-MAX_HISTORY_MESSAGES:]
    ]

# Sidebar controls
models = get_free_models()
with st.sidebar:
    st.markdown("## ✦ NEXUS")
    st.caption("YOUR AI WORKSPACE")
    st.divider()
    mode = st.radio(
        "Mode operasi", ["AUTO", "TEAM"],
        index=0 if st.session_state.mode == "AUTO" else 1,
        horizontal=True,
    )
    st.session_state.mode = mode

    options = [{"id": "openrouter/free", "name": "NEXUS Smart Router"}] + models
    ids = [item["id"] for item in options]
    if st.session_state.model_id not in ids:
        st.session_state.model_id = "openrouter/free"
    selected = st.selectbox(
        "Pilih model",
        options,
        index=ids.index(st.session_state.model_id),
        format_func=lambda item: item["name"],
    )
    st.session_state.model_id = selected["id"]
    st.caption(f"{len(models)} model gratis terdeteksi")

    if st.button("↻ Refresh daftar model", use_container_width=True):
        get_free_models.clear()
        st.rerun()

    st.divider()
    st.session_state.temperature = st.slider(
        "Kreativitas", 0.0, 1.5, float(st.session_state.temperature), 0.1
    )
    conversations = WORKSPACE.list_conversations(limit=40)
    conversation_map = {item["id"]: item["title"] for item in conversations}
    if st.button("＋ Chat baru", use_container_width=True):
        st.session_state.conversation_id = WORKSPACE.create_conversation()
        st.session_state.messages = []
        st.session_state.pop("workspace_conversation", None)
        st.rerun()
    if conversations:
        current_id = st.session_state.conversation_id
        ids_for_select = [item["id"] for item in conversations]
        if current_id not in ids_for_select:
            current_id = ids_for_select[0]
            st.session_state.conversation_id = current_id
            loaded = WORKSPACE.get_conversation(current_id)
            st.session_state.messages = loaded["messages"] if loaded else []
        chosen_id = st.selectbox("Workspace · Riwayat chat", ids_for_select, index=ids_for_select.index(current_id), format_func=lambda item_id: conversation_map.get(item_id, f"Chat {item_id}"), key="workspace_conversation")
        if chosen_id != st.session_state.conversation_id:
            st.session_state.conversation_id = chosen_id
            loaded = WORKSPACE.get_conversation(chosen_id)
            st.session_state.messages = loaded["messages"] if loaded else []
            st.rerun()
        if st.button("Hapus chat ini", use_container_width=True):
            WORKSPACE.delete_conversation(st.session_state.conversation_id)
            st.session_state.conversation_id = WORKSPACE.create_conversation()
            st.session_state.messages = []
            st.session_state.pop("workspace_conversation", None)
            st.rerun()
    with st.expander("🧠 Memori jangka panjang", expanded=False):
        st.caption("Memori disimpan lokal di SQLite. NEXUS hanya mengingat hal yang kamu simpan sendiri.")
        memory_draft = st.text_area("Simpan informasi untuk diingat", max_chars=2000, key="memory_draft")
        if st.button("Simpan memori", key="save_memory", use_container_width=True):
            try:
                MEMORY_STORE.add(memory_draft)
                st.success("Memori tersimpan.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
        saved_memories = MEMORY_STORE.list(limit=20)
        if saved_memories:
            st.caption(f"{len(saved_memories)} memori terbaru")
            for item in saved_memories:
                st.markdown(f"**#{item['id']}** · {item['content']}")
                if st.button("Hapus", key=f"delete_memory_{item['id']}"):
                    MEMORY_STORE.delete(item["id"])
                    st.rerun()
            if st.button("Hapus semua memori", key="clear_memories", use_container_width=True):
                MEMORY_STORE.clear()
                st.rerun()
        else:
            st.caption("Belum ada memori tersimpan.")

    st.divider()
    st.caption("NEXUS AI · OpenRouter · Free models")

# Header
st.markdown("""
<div class="nx-top">
  <div class="nx-logo">NEXUS<span>.</span></div>
  <div class="nx-status">● READY TO THINK</div>
</div>
<div class="nx-hero">
  <div class="nx-mark">✦</div>
  <h1>Intelligence, unified.</h1>
  <p>Satu ruang untuk bertanya, berpikir, membuat, dan menemukan.</p>
  <span class="nx-chip">SMART ROUTING</span>
  <span class="nx-chip">MULTI-AGENT TEAM</span>
  <span class="nx-chip">FREE MODELS</span>
</div>
""", unsafe_allow_html=True)

with st.expander("🧰 Tools cepat · Kalkulator", expanded=False):
    expression = st.text_input("Ekspresi", placeholder="Contoh: sqrt(144) + 25 * 2", key="calc_expression")
    if st.button("Hitung", key="calculate_expression"):
        try:
            st.success(f"Hasil: {safe_calculate(expression)}")
        except Exception as exc:
            st.error(str(exc))

with st.expander("＋ Lampirkan dokumen", expanded=False):
    uploaded = st.file_uploader(
        "TXT, MD, CSV, JSON, PDF, DOCX, PY, HTML, CSS, JS",
        type=["txt", "md", "csv", "json", "pdf", "docx", "py", "html", "css", "js"],
        key="nexus_upload",
    )
    if uploaded:
        st.caption(f"File siap dianalisis: {uploaded.name}")
        if uploaded.name.lower().endswith(".csv"):
            try:
                preview = pd.read_csv(io.BytesIO(uploaded.getvalue()), nrows=5000)
                st.caption(f"Pratinjau maksimal 5.000 baris · {len(preview.columns)} kolom")
                st.dataframe(preview.head(100), use_container_width=True)
                numeric = preview.select_dtypes(include="number")
                if not numeric.empty:
                    st.markdown("**Ringkasan kolom numerik**")
                    st.dataframe(numeric.describe().round(3), use_container_width=True)
            except Exception as exc:
                st.warning(f"Pratinjau CSV tidak tersedia: {exc}")

if not st.session_state.messages:
    st.markdown(
        "<p style='text-align:center;color:#928a9f;font-size:12px;letter-spacing:1.3px'>MULAI DARI SINI</p>",
        unsafe_allow_html=True,
    )
    prompts = [
        "Bantu aku membuat website modern",
        "Jelaskan topik sulit dengan sederhana",
        "Buat ide konten yang menarik",
        "Analisis dan bandingkan dua pilihan",
    ]
    cols = st.columns(2)
    for i, suggestion in enumerate(prompts):
        if cols[i % 2].button(suggestion, use_container_width=True, key=f"suggest_{i}"):
            st.session_state.pending_prompt = suggestion
            st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and message.get("model"):
            st.caption(f"✦ {message['model']}")

prompt = st.chat_input("Tulis pesan untuk NEXUS...")
if not prompt and st.session_state.get("pending_prompt"):
    prompt = st.session_state.pop("pending_prompt")

if prompt:
    if uploaded:
        try:
            file_text = extract_upload(uploaded)
            prompt += f"\n\n[Konten lampiran: {uploaded.name}]\n{file_text}"
        except Exception as exc:
            st.error(f"Gagal membaca lampiran: {exc}")
            st.stop()

    if len(prompt) > MAX_PROMPT_CHARS:
        prompt = prompt[:MAX_PROMPT_CHARS]
        st.warning(f"Pesan terlalu panjang dan dipotong menjadi {MAX_PROMPT_CHARS:,} karakter agar permintaan tetap stabil.")

    st.session_state.messages.append({"role": "user", "content": prompt})
    WORKSPACE.save_conversation(st.session_state.conversation_id, st.session_state.messages)
    with st.chat_message("user"):
        st.markdown(prompt[:5000] + ("\n\n[Konten dipersingkat pada tampilan.]" if len(prompt) > 5000 else ""))

    answer, used_model = "", ""
    try:
        api_key = get_api_key()
        task, task_instruction = detect_task(prompt)
        history = build_history()
        memory_context = MEMORY_STORE.context()
        if memory_context:
            task_instruction += "\n\nKonteks memori yang disimpan pengguna (gunakan hanya bila relevan):\n" + memory_context

        with st.chat_message("assistant"):
            if st.session_state.mode == "AUTO":
                st.caption(f"✦ AUTO INTELLIGENCE · {task}")
                with st.spinner("NEXUS sedang berpikir..."):
                    used_model, answer = ask_ai_with_fallback(
                        api_key,
                        st.session_state.model_id,
                        [{"role": "system", "content": task_instruction}] + history,
                        st.session_state.temperature,
                        models,
                    )
                st.markdown(answer)
                st.caption(f"Powered by {used_model}")

            else:
                if len(models) < 2:
                    raise RuntimeError("Belum tersedia minimal dua model gratis. Gunakan AUTO atau refresh daftar model.")

                # Agents receive different responsibilities instead of identical prompts.
                agent_roles = [
                    ("ANALYST", "Analisis masalah, fakta, kebutuhan, dan asumsi. Temukan poin penting."),
                    ("CRITIC", "Tinjau masalah secara kritis. Cari kelemahan, risiko, kesalahan, dan alternatif."),
                    ("SOLUTION DESIGNER", "Rancang solusi praktis, langkah implementasi, dan contoh bila perlu."),
                ]
                selected_agents = models[:]
                # Rotate selection between requests without relying on random model choice.
                selected_agents = selected_agents[:min(3, len(selected_agents))]
                results = []
                failures = []

                st.caption("✦ MULTI-AGENT COLLABORATION")
                for index, (role, role_prompt) in enumerate(agent_roles[:len(selected_agents)]):
                    model_id = selected_agents[index]["id"]
                    with st.spinner(f"{role} sedang bekerja..."):
                        try:
                            model_name, result = ask_ai(
                                api_key,
                                model_id,
                                [{"role": "system", "content": role_prompt + ("\n\nKonteks memori pengguna:\n" + memory_context if memory_context else "")}] + history,
                                st.session_state.temperature,
                            )
                            results.append((role, model_name, result))
                            with st.expander(f"{role} · {model_name}", expanded=(index == 0)):
                                st.markdown(result)
                        except Exception as exc:
                            failures.append(f"{role}: {str(exc)[:180]}")

                if not results:
                    raise RuntimeError("Semua agent gagal. Coba AUTO atau refresh model gratis.")

                if failures:
                    st.warning("Sebagian agent gagal: " + " | ".join(failures))

                combined = "\n\n".join(
                    f"### {role} ({model})\n{result}"
                    for role, model, result in results
                )
                synthesis_prompt = (
                    "Kamu adalah NEXUS, editor dan pemimpin tim. Sintesis hasil para agent. "
                    "Gabungkan poin yang kuat, selesaikan perbedaan, tandai ketidakpastian, "
                    "dan berikan jawaban akhir yang runtut. Jangan mengarang fakta.\n\n"
                    + combined
                )
                with st.spinner("NEXUS menyatukan hasil..."):
                    try:
                        used_model, answer = ask_ai(
                            api_key,
                            "openrouter/free",
                            [{"role": "user", "content": synthesis_prompt}],
                            st.session_state.temperature,
                        )
                    except Exception:
                        answer = "## Ringkasan hasil TEAM\n\n" + combined
                        used_model = "Team fallback (tanpa sintesis)"

                st.divider()
                st.markdown("### ✦ NEXUS synthesis")
                st.markdown(answer)
                st.caption(f"{len(results)} agent berhasil")

        st.session_state.messages.append({
            "role": "assistant", "content": answer, "model": used_model
        })
        WORKSPACE.save_conversation(st.session_state.conversation_id, st.session_state.messages)

    except Exception as exc:
        error = str(exc)
        st.error(f"NEXUS: {error}")
        st.session_state.messages.append({
            "role": "assistant",
            "content": f"**Terjadi kendala:** {error}",
            "model": "",
        })
        WORKSPACE.save_conversation(st.session_state.conversation_id, st.session_state.messages)

if st.session_state.messages:
    export_data = {
        "app": APP_NAME,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "messages": st.session_state.messages,
    }
    st.download_button(
        "↓ Ekspor percakapan (.json)",
        data=json.dumps(export_data, ensure_ascii=False, indent=2),
        file_name="nexus-chat.json",
        mime="application/json",
    )
