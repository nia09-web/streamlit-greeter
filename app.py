import streamlit as st
from groq import Groq
import os

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

st.set_page_config(page_title="🌍 Multilingual Task Greeter", page_icon="🌍", layout="centered")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Sora:wght@300;400;600;700&family=Space+Mono:wght@400;700&display=swap');
    html, body, [class*="css"] { font-family: 'Sora', sans-serif; }
    .stApp { background: linear-gradient(135deg, #0f0c29, #302b63, #24243e); min-height: 100vh; }
    h1 { font-family: 'Space Mono', monospace !important; color: #f0e6ff !important; text-align: center; font-size: 2rem !important; }
    .subtitle { text-align: center; color: #b39ddb; font-size: 1rem; margin-bottom: 2rem; font-weight: 300; }
    .stChatMessage { background: rgba(255,255,255,0.05) !important; border: 1px solid rgba(255,255,255,0.1) !important; border-radius: 16px !important; }
    label { color: #b39ddb !important; font-size: 0.85rem !important; font-weight: 600 !important; }
    .stChatMessage p { color: #f0e6ff !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("# 🌍 Multilingual Task Greeter")
st.markdown('<p class="subtitle">Tell me your task — I\'ll greet you from around the world 🗺️</p>', unsafe_allow_html=True)

LANGUAGES = [
    "🌐 Surprise Me (Random Mix)",
    "🇫🇷 French", "🇩🇪 German", "🇯🇵 Japanese", "🇪🇸 Spanish",
    "🇮🇳 Hindi", "🇷🇺 Russian", "🇵🇹 Portuguese", "🇮🇹 Italian",
    "🇰🇷 Korean", "🇨🇳 Chinese (Mandarin)", "🇦🇪 Arabic", "🇳🇱 Dutch",
    "🇹🇷 Turkish", "🇸🇪 Swedish", "🇬🇷 Greek"
]

col1, col2 = st.columns([3, 1])
with col1:
    selected_lang = st.selectbox("Choose greeting language", LANGUAGES)
with col2:
    num_langs = st.selectbox("# of languages", [1, 2, 3, 5], index=1)

st.markdown("---")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Describe your task or project..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    if selected_lang == "🌐 Surprise Me (Random Mix)":
        lang_instruction = f"Pick {num_langs} completely random, diverse languages from around the world."
    else:
        lang_name = selected_lang.split(" ", 1)[1]
        lang_instruction = f"Use {lang_name} as the primary language, plus {num_langs - 1} other diverse language(s)." if num_langs > 1 else f"Use {lang_name} only."

    system_prompt = f"""You are a warm, enthusiastic multilingual assistant.
When the user describes a task:
1. Greet them warmly and acknowledge their task.
2. {lang_instruction}
3. For each language: show the greeting in that language (with native script), then transliteration in italics, then English translation in parentheses.
4. Add a short encouraging note in English at the end.
5. Use emojis and flags."""

    with st.chat_message("assistant"):
        with st.spinner("Gathering greetings from around the globe 🌍..."):
            try:
                response = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        *[{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
                    ],
                    max_tokens=1024
                )
                reply = response.choices[0].message.content
            except Exception as e:
                reply = f"❌ Error: {str(e)}"
        st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})

if st.session_state.messages:
    if st.button("🗑️ Clear conversation"):
        st.session_state.messages = []
        st.rerun()
