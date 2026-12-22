
import streamlit as st
import requests

st.set_page_config(
    page_title="NEXUS AI",
    page_icon="🌐"
)

st.title("🌐 NEXUS AI")
st.caption("Your Unified AI Command Center")

st.info("Mode AUTO aktif. Mode TEAM akan kita bangun berikutnya.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Tanyakan sesuatu kepada NEXUS...")

if prompt:
    st.session_state.messages.append(
        {"role": "user", "content": prompt}
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {st.secrets['OPENROUTER_API_KEY']}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "openrouter/free",
                    "messages": st.session_state.messages
                },
                timeout=90
            )

            response.raise_for_status()
            answer = response.json()["choices"][0]["message"]["content"]
            st.markdown(answer)

            st.session_state.messages.append(
                {"role": "assistant", "content": answer}
            )

        except Exception as e:
            st.error(f"Koneksi gagal: {e}")
