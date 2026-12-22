
import streamlit as st
import requests
import random

st.set_page_config(
    page_title="NEXUS AI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed"
)

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODELS_URL = "https://openrouter.ai/api/v1/models"

# =========================
# PREMIUM DESIGN
# =========================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #09090b;
    --panel: #111114;
    --line: #242429;
    --muted: #85858f;
    --text: #f4f4f5;
    --accent: #a78bfa;
}

.stApp {
    background:
        radial-gradient(ellipse at 50% -20%, #292044 0%, transparent 48%),
        #09090b;
    color: var(--text);
    font-family: 'DM Sans', sans-serif;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    max-width: 900px;
    padding-top: 2rem;
    padding-bottom: 5rem;
}

#MainMenu, footer {
    visibility: hidden;
}

h1, h2, h3 {
    font-family: 'Manrope', sans-serif !important;
    letter-spacing: -1px;
}

.nexus-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 0 24px 0;
    border-bottom: 1px solid #242429;
    margin-bottom: 65px;
}

.nexus-brand {
    font-family: 'Manrope', sans-serif;
    font-size: 19px;
    font-weight: 800;
    letter-spacing: 3px;
    color: #ffffff;
}

.nexus-brand span {
    color: #a78bfa;
}

.nexus-status {
    color: #92929d;
    font-size: 12px;
    letter-spacing: 1px;
}

.hero {
    text-align: center;
    margin: 0 auto 45px auto;
}

.hero-icon {
    width: 62px;
    height: 62px;
    border-radius: 22px;
    margin: auto auto 25px auto;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 29px;
    color: #ddd6fe;
    background: linear-gradient(145deg,#29213f,#15131d);
    border: 1px solid #453568;
    box-shadow: 0 0 45px #8b5cf626;
}

.hero h1 {
    font-size: clamp(32px, 6vw, 48px);
    font-weight: 800;
    margin-bottom: 12px;
    background: linear-gradient(90deg,#ffffff,#c4b5fd,#e9d5ff);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero p {
    color: #92929d;
    font-size: 14px;
}

.section-label {
    font-size: 11px;
    color: #85858f;
    letter-spacing: 2px;
    font-weight: 700;
    margin-bottom: 12px;
}

[data-testid="stChatMessage"] {
    background: #111114;
    border: 1px solid #25252b;
    border-radius: 18px;
    padding: 18px;
    margin-bottom: 15px;
}

[data-testid="stChatInput"] {
    border: 1px solid #34313e !important;
    border-radius: 19px !important;
    background: #141318 !important;
    box-shadow: 0 0 35px #8b5cf610;
}

[data-testid="stChatInput"] textarea {
    color: white !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #777480 !important;
}

.stButton button {
    border-radius: 12px;
    border: 1px solid #393343;
    background: #17151c;
    color: #eeeeF4;
    transition: all .2s ease;
}

.stButton button:hover {
    border-color: #a78bfa;
    background: #24202f;
    color: white;
}

[data-testid="stSidebar"] {
    background: #101014;
    border-right: 1px solid #292930;
}

[data-testid="stSidebar"] * {
    color: #eeeeF4;
}

.stSelectbox > div > div,
.stRadio > div {
    background: #17171c;
    border-radius: 12px;
}

hr {
    border-color: #292930;
}

div[data-testid="stExpander"] {
    background: #111114;
    border: 1px solid #292930;
    border-radius: 14px;
}

div[data-testid="stAlert"] {
    border-radius: 13px;
}

@media (max-width: 640px) {
    .block-container {
        padding: 1rem 1rem 4rem 1rem;
    }
    .nexus-top {
        margin-bottom: 45px;
    }
    .hero h1 {
        font-size: 34px;
    }
    .hero {
        margin-bottom: 35px;
    }
}
</style>
""", unsafe_allow_html=True)


# =========================
# SESSION
# =========================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "mode" not in st.session_state:
    st.session_state.mode = "AUTO"


# =========================
# MODEL CATALOG
# =========================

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


# =========================
# AI CONNECTION
# =========================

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

    if not isinstance(answer, str):
        answer = str(answer)

    return data.get("model", model), answer


# =========================
# TASK DETECTION
# =========================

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
        "riset", "research", "analisis",
        "bandingkan", "sejarah", "teori"
    ]):
        return "RESEARCH", (
            "Berikan analisis mendalam dan terstruktur. "
            "Bedakan fakta dengan dugaan."
        )

    if any(x in p for x in [
        "ide", "cerita", "desain", "konten",
        "nama", "kreatif", "caption"
    ]):
        return "CREATIVE", (
            "Gunakan pendekatan kreatif dan menarik."
        )

    return "GENERAL", (
        "Jawab secara cerdas, akurat, dan mudah dipahami."
    )


# =========================
# SIDEBAR
# =========================

free_models = get_free_models()

with st.sidebar:
    st.markdown("## ✦ NEXUS")
    st.caption("PERSONAL AI WORKSPACE")

    st.divider()

    st.markdown("**OPERATING MODE**")

    mode = st.radio(
        "Mode",
        ["AUTO", "TEAM"],
        index=0 if st.session_state.mode == "AUTO" else 1,
        horizontal=True,
        label_visibility="collapsed"
    )

    st.session_state.mode = mode

    st.divider()

    st.markdown("**MODEL SELECTION**")
    st.caption(f"{len(free_models)} free models detected")

    if st.button("↻ Refresh models", use_container_width=True):
        get_free_models.clear()
        st.rerun()

    model_options = [
        {"name": "NEXUS Smart Router", "id": "openrouter/free"}
    ] + free_models

    selected = st.selectbox(
        "Model",
        model_options,
        format_func=lambda x: x["name"]
    )

    selected_model = selected["id"]

    st.divider()

    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.caption("NEXUS AI · Premium Edition")


# =========================
# HEADER
# =========================

st.markdown("""
<div class="nexus-top">
    <div class="nexus-brand">NEXUS<span>.</span></div>
    <div class="nexus-status">● SYSTEM ONLINE</div>
</div>

<div class="hero">
    <div class="hero-icon">✦</div>
    <h1>Intelligence, unified.</h1>
    <p>One space. Multiple perspectives. Limitless possibilities.</p>
</div>
""", unsafe_allow_html=True)


# =========================
# EMPTY STATE
# =========================

if not st.session_state.messages:
    st.markdown(
        '<div style="text-align:center;color:#777480;'
        'font-size:12px;letter-spacing:1px;margin-bottom:25px;">'
        'YOUR NEXT IDEA STARTS HERE'
        '</div>',
        unsafe_allow_html=True
    )


# =========================
# CHAT HISTORY
# =========================

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


# =========================
# CHAT INPUT
# =========================

prompt = st.chat_input("Message NEXUS...")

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

                st.caption(f"✦ AUTO INTELLIGENCE · {task}")

                messages = [
                    {"role": "system", "content": instruction}
                ] + history

                with st.spinner("NEXUS is thinking..."):
                    model, answer = ask_ai(
                        api_key,
                        selected_model,
                        messages
                    )

                st.caption(f"Powered by {model}")
                st.markdown(answer)

            else:

                st.caption("✦ MULTI-AGENT COLLABORATION")
                st.markdown("### Team analysis")

                if len(free_models) < 3:
                    st.warning(
                        "Belum tersedia cukup model gratis. "
                        "Silakan gunakan AUTO."
                    )
                    st.stop()

                selected_team = random.sample(free_models, 3)

                results = []
                failures = []

                for i, item in enumerate(selected_team):

                    try:
                        with st.spinner(
                            f"Agent {i+1} is thinking..."
                        ):
                            model, result = ask_ai(
                                api_key,
                                item["id"],
                                [
                                    {
                                        "role": "system",
                                        "content": (
                                            "Jawab secara mandiri, "
                                            "akurat, dan jelas."
                                        )
                                    }
                                ] + history
                            )

                        results.append((model, result))

                        with st.expander(
                            f"Agent {i+1} · {model}",
                            expanded=True
                        ):
                            st.markdown(result)

                    except Exception as err:
                        failures.append(
                            f"Agent {i+1}: {str(err)[:250]}"
                        )

                if not results:
                    raise Exception(
                        "Semua agent gagal memberikan jawaban. "
                        "Silakan coba AUTO atau TEAM lagi nanti."
                    )

                if failures:
                    st.warning(
                        f"{len(failures)} agent tidak berhasil "
                        "menyelesaikan permintaan."
                    )

                combined = "\n\n".join(
                    f"Agent {i+1} ({model}):\n{result}"
                    for i, (model, result) in enumerate(results)
                )

                with st.spinner("NEXUS is synthesizing..."):

                    try:
                        _, answer = ask_ai(
                            api_key,
                            "openrouter/free",
                            [{
                                "role": "user",
                                "content": (
                                    "Kamu adalah NEXUS. Analisis "
                                    "jawaban para agent berikut. "
                                    "Temukan kesamaan dan perbedaan, "
                                    "periksa kesalahan, lalu buat "
                                    "kesimpulan terbaik. Jangan "
                                    "mengarang fakta.\n\n"
                                    + combined
                                )
                            }]
                        )

                    except Exception:
                        answer = (
                            "### Ringkasan hasil TEAM\n\n"
                            + combined
                        )

                st.divider()
                st.markdown("### ✦ NEXUS synthesis")
                st.markdown(answer)

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer
        })

    except Exception as e:
        st.error(f"NEXUS error: {str(e)[:500]}")
