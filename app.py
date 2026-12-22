import streamlit as st

st.set_page_config(
    page_title="NEXUS AI",
    page_icon="🌐",
    layout="wide"
)

st.title("🌐 NEXUS AI")
st.caption("Your Unified AI Command Center")

mode = st.selectbox(
    "Pilih mode",
    ["AUTO", "TEAM"]
)

model = st.selectbox(
    "Pilih AI",
    ["GPT", "Claude", "Gemini", "Kimi"]
)

st.write("Mode:", mode)
st.write("Model:", model)

prompt = st.chat_input("Tanyakan sesuatu kepada NEXUS...")

if prompt:
    st.chat_message("user").write(prompt)
    st.info("NEXUS siap dihubungkan ke AI.")
