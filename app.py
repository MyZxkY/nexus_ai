

import streamlit as st
import requests

st.set_page_config(page_title="NEXUS AI", page_icon="🌐")

API_URL = "https://openrouter.ai/api/v1/chat/completions"

st.title("🌐 NEXUS AI")
st.caption("Your Unified AI Command Center")

mode = st.selectbox("Pilih mode", ["AUTO", "TEAM"])

def ask_ai(api_key, messages):
    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": "openrouter/free",
            "messages": messages
        },
        timeout=120
    )
    response.raise_for_status()
    data = response.json()
    answer = data["choices"][0]["message"]["content"]
    model = data.get("model", "Free model")
    return model, answer

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Tanyakan sesuatu kepada NEXUS...")

if prompt:
    st.session_state.messages.append(
        {"role": "user", "content": prompt}
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        api_key = st.secrets["OPENROUTER_API_KEY"]
        history = st.session_state.messages[-10:]

        with st.chat_message("assistant"):
            if mode == "AUTO":
                with st.spinner("NEXUS sedang berpikir..."):
                    model, answer = ask_ai(api_key, history)
                st.caption(f"Model: {model}")
                st.markdown(answer)

            else:
                results = []

                for i in range(3):
                    with st.spinner(
                        f"TEAM sedang bekerja... ({i+1}/3)"
                    ):
                        model, answer = ask_ai(api_key, history)
                        results.append((model, answer))

                st.subheader("Pendapat para AI")

                for i, (model, answer) in enumerate(results):
                    st.markdown(f"### AI {i+1} — {model}")
                    st.write(answer)

                combined = "\n\n".join(
                    f"AI {i+1} ({model}):\n{answer}"
                    for i, (model, answer) in enumerate(results)
                )

                with st.spinner("NEXUS menyatukan jawaban..."):
                    _, answer = ask_ai(
                        api_key,
                        [{
                            "role": "user",
                            "content": (
                                "Gabungkan tiga jawaban berikut menjadi "
                                "satu jawaban terbaik. Periksa perbedaan "
                                "pendapat, koreksi kesalahan, dan jangan "
                                "mengarang fakta:\n\n" + combined
                            )
                        }]
                    )

                st.subheader("Kesimpulan NEXUS")
                st.markdown(answer)

        st.session_state.messages.append(
            {"role": "assistant", "content": answer}
        )

    except Exception as e:
        st.error(f"Terjadi masalah: {e}")
