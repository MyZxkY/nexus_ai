
import streamlit as st
import requests
import random

st.set_page_config(
    page_title="NEXUS AI 2.0",
    page_icon="🌐",
    layout="wide"
)

# ===== DESIGN =====
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg,#080D19,#101A2D,#111827);
    color: #F1F5F9;
}
.block-container {
    max-width: 1100px;
    padding-top: 2rem;
}
h1, h2, h3 {
    color: #F8FAFC !important;
}
.nexus-card {
    background: linear-gradient(135deg,#17243A,#111827);
    border: 1px solid #293B59;
    border-radius: 18px;
    padding: 20px;
    margin-bottom: 12px;
}
.nexus-sub {
    color: #94A3B8;
    font-size: 14px;
}
.stButton button {
    border-radius: 12px;
    border: 1px solid #45618A;
    background: #172B49;
    color: white;
}
[data-testid="stChatMessage"] {
    background: #111D30;
    border: 1px solid #263852;
    border-radius: 15px;
}
</style>
""", unsafe_allow_html=True)

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODELS_URL = "https://openrouter.ai/api/v1/models"

# ===== SESSION =====
if "messages" not in st.session_state:
    st.session_state.messages = []

if "team_results" not in st.session_state:
    st.session_state.team_results = []

# ===== MODEL LIST =====
@st.cache_data(ttl=300)
def get_free_models():
    try:
        r = requests.get(MODELS_URL, timeout=20)
        r.raise_for_status()
        models = r.json().get("data", [])

        free = []
        for m in models:
            pricing = m.get("pricing", {})
            try:
                is_free = (
                    float(pricing.get("prompt", -1)) == 0
                    and float(pricing.get("completion", -1)) == 0
                )
            except (ValueError, TypeError):
                is_free = False

            if is_free:
                free.append({
                    "id": m["id"],
                    "name": m.get("name", m["id"])
                })

        return free
    except Exception:
        return []

# ===== AI CONNECTION =====
def ask_ai(api_key, model, messages):
    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "X-Title": "NEXUS AI"
        },
        json={
            "model": model,
            "messages": messages,
            "temperature": 0.7
        },
        timeout=120
    )

    response.raise_for_status()
    data = response.json()

    answer = data["choices"][0]["message"]["content"]
    actual_model = data.get("model", model)

    return actual_model, answer

# ===== AUTO INTELLIGENCE =====
def detect_task(prompt):
    p = prompt.lower()

    if any(x in p for x in [
        "kode", "coding", "python", "javascript",
        "program", "website", "bug", "html"
    ]):
        return "CODING", (
            "Bertindak sebagai ahli pemrograman. "
            "Berikan solusi teknis yang benar dan jelas."
        )

    if any(x in p for x in [
        "riset", "research", "analisis", "bandingkan",
        "sejarah", "teori", "penelitian"
    ]):
        return "RESEARCH", (
            "Berikan analisis mendalam, terstruktur, "
            "dan bedakan fakta dengan dugaan."
        )

    if any(x in p for x in [
        "ide", "cerita", "desain", "konten",
        "nama", "kreatif", "caption"
    ]):
        return "CREATIVE", (
            "Gunakan pendekatan kreatif, menarik, "
            "dan berikan hasil yang orisinal."
        )

    return "GENERAL", (
        "Jawab secara cerdas, akurat, dan mudah dipahami."
    )

# ===== HEADER =====
st.markdown("""
<div class="nexus-card">
    <h1>🌐 NEXUS AI</h1>
    <div class="nexus-sub">
        YOUR UNIFIED AI COMMAND CENTER · VERSION 2.0
    </div>
</div>
""", unsafe_allow_html=True)

free_models = get_free_models()

# ===== SIDEBAR =====
with st.sidebar:
    st.title("⚙️ NEXUS CONTROL")

    mode = st.radio(
        "Operating Mode",
        ["AUTO", "TEAM"]
    )

    st.divider()

    st.subheader("🧠 Model Catalog")
    st.caption(f"{len(free_models)} model gratis terdeteksi")

    if st.button("🔄 Refresh Models"):
        get_free_models.clear()
        st.rerun()

    if free_models:
        model_options = {
            "AUTO (Smart Router)": "openrouter/free"
        }

        for m in free_models:
            model_options[m["name"]] = m["id"]

        selected_name = st.selectbox(
            "Pilih model",
            list(model_options.keys())
        )
        selected_model = model_options[selected_name]
    else:
        selected_model = "openrouter/free"
        st.warning("Katalog model belum dapat dimuat.")

    st.divider()

    if st.button("🗑️ Clear Chat"):
        st.session_state.messages = []
        st.session_state.team_results = []
        st.rerun()

    st.caption("NEXUS AI 2.0")

# ===== STATUS =====
col1, col2 = st.columns(2)

with col1:
    st.markdown(
        '<div class="nexus-card">🟢 Gateway<br>'
        '<b>OpenRouter</b></div>',
        unsafe_allow_html=True
    )

with col2:
    st.markdown(
        f'<div class="nexus-card">🧠 Available Models<br>'
        f'<b>{len(free_models)} Free Models</b></div>',
        unsafe_allow_html=True
    )

# ===== CHAT HISTORY =====
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ===== CHAT INPUT =====
prompt = st.chat_input("Ask NEXUS anything...")

if prompt:
    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        api_key = st.secrets["OPENROUTER_API_KEY"]

        task, instruction = detect_task(prompt)

        history = st.session_state.messages[-10:]

        with st.chat_message("assistant"):

            if mode == "AUTO":
                st.caption(f"🧠 AUTO INTELLIGENCE · {task}")

                messages = [
                    {"role": "system", "content": instruction}
                ] + history

                with st.spinner("NEXUS sedang berpikir..."):
                    model, answer = ask_ai(
                        api_key,
                        selected_model,
                        messages
                    )

                st.caption(f"Model: {model}")
                st.markdown(answer)

            else:
                st.subheader("🤝 TEAM MODE")

                if len(free_models) < 3:
                    st.error(
                        "Belum tersedia 3 model gratis berbeda. "
                        "Coba lagi nanti atau gunakan AUTO."
                    )
                    st.stop()

                selected_team = random.sample(
                    free_models, 3
                )

                results = []

                for i, item in enumerate(selected_team):
                    with st.spinner(
                        f"AI TEAM {i+1} sedang bekerja..."
                    ):
                        model, answer = ask_ai(
                            api_key,
                            item["id"],
                            [
                                {
                                    "role": "system",
                                    "content": (
                                        "Jawab pertanyaan secara mandiri, "
                                        "akurat, dan jelas."
                                    )
                                }
                            ] + history
                        )

                    results.append((model, answer))

                    with st.expander(
                        f"🧠 AI {i+1} · {model}",
                        expanded=True
                    ):
                        st.markdown(answer)

                combined = "\n\n".join(
                    f"AI {i+1} ({model}):\n{answer}"
                    for i, (model, answer) in enumerate(results)
                )

                with st.spinner("NEXUS menyatukan pendapat..."):
                    _, answer = ask_ai(
                        api_key,
                        "openrouter/free",
                        [{
                            "role": "user",
                            "content": (
                                "Kamu adalah NEXUS, penyusun kesimpulan. "
                                "Analisis ketiga jawaban ini, temukan "
                                "kesamaan dan perbedaan, koreksi "
                                "kesalahan, lalu berikan kesimpulan "
                                "terbaik tanpa mengarang fakta:\n\n"
                                + combined
                            )
                        }]
                    )

                st.markdown("---")
                st.subheader("✨ KESIMPULAN NEXUS")
                st.markdown(answer)

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer
        })

    except Exception as e:
        st.error(f"Terjadi masalah: {e}")
