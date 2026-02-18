import streamlit as st
import requests
import json
import uuid
import pypdf

# Configuration
API_URL = "http://localhost:8000/api/v1"

st.set_page_config(page_title="BOT GPT", page_icon="🤖", layout="wide")

# Session State Initialization
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "mode" not in st.session_state:
    st.session_state.mode = "open"
# Default email to a fixed one for "auth" persistence across refreshes for demo
if "user_email" not in st.session_state:
    st.session_state.user_email = "user@botgpt.ai"

def load_history(conv_id):
    """Load messages for a conversation ID"""
    try:
        res = requests.get(f"{API_URL}/conversations/{conv_id}")
        if res.status_code == 200:
            data = res.json()
            st.session_state.messages = []
            for msg in data.get("messages", []):
                # Map backend msg to frontend format
                st.session_state.messages.append({
                    "role": msg["role"],
                    "content": msg["content"],
                    # "summary": ... # Summary isn't stored in msg level in DB model properly for display, 
                    # but we can improve this later. For now, history load won't show past summaries.
                })
            st.session_state.conversation_id = conv_id
            st.session_state.mode = data.get("mode", "open")
    except Exception as e:
        st.error(f"Failed to load history: {e}")

def delete_conversation(conv_id):
    try:
        requests.delete(f"{API_URL}/conversations/{conv_id}")
        if st.session_state.conversation_id == conv_id:
            st.session_state.conversation_id = None
            st.session_state.messages = []
        st.rerun()
    except Exception as e:
        st.error(f"Failed to delete: {e}")

# Sidebar
with st.sidebar:
    st.title("🤖 BOT GPT Settings")
    
    st.caption(f"Logged in as: {st.session_state.user_email}")
    
    st.divider()
    
    # Conversation History
    left_col, right_col = st.columns([0.8, 0.2])
    with left_col:
        st.subheader("🕑 History")
    with right_col:
        if st.button("🔄"):
            st.rerun()
    # Fetch user conversations
    try:
        # We need a stable email to fetch history.
        # Ensure email is set cleanly.
        user_email = st.session_state.user_email.strip()
        if user_email:
            hist_res = requests.get(f"{API_URL}/users/{user_email}/conversations")
            if hist_res.status_code == 200:
                conversations = hist_res.json()
                # Sort by id desc (newest first)
                conversations.sort(key=lambda x: x['id'], reverse=True)
                
                for conv in conversations:
                    col1, col2 = st.columns([0.8, 0.2])
                    with col1:
                        # Label: ID - Mode - Date(ish)
                        label = f"#{conv['id']} ({conv['mode'].upper()})"
                        if st.button(label, key=f"load_{conv['id']}", use_container_width=True):
                            load_history(conv['id'])
                    with col2:
                        if st.button("🗑️", key=f"del_{conv['id']}"):
                            delete_conversation(conv['id'])
            else:
                st.write("No conversations found.")
    except Exception as e:
        st.caption(f"Could not load history")

    st.divider()
    
    st.subheader("📝 New Chat")
    mode_option = st.radio("Mode", ["Open Chat", "RAG (Document Based)"])
    new_mode = "open" if mode_option == "Open Chat" else "rag"
    
    if st.button("Start New Conversation", type="primary"):
        st.session_state.mode = new_mode
        st.session_state.conversation_id = None
        st.session_state.messages = []
        
        # Create immediately
        try:
            res = requests.post(f"{API_URL}/conversations", json={
                "user_email": st.session_state.user_email,
                "mode": st.session_state.mode
            })
            if res.status_code == 200:
                data = res.json()
                st.session_state.conversation_id = data["id"]
                st.rerun()
        except Exception as e:
            st.error(f"Error creating chat: {e}")

    if st.session_state.mode == "rag":
        st.divider()
        st.caption("RAG Settings")
        uploaded_file = st.file_uploader("Upload Document (TXT/PDF)", type=["txt", "pdf"])
        if uploaded_file and st.button("Ingest"):
            content = ""
            try:
                if uploaded_file.name.endswith(".pdf"):
                    reader = pypdf.PdfReader(uploaded_file)
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            content += page_text + "\n"
                else:
                    content = uploaded_file.read().decode("utf-8")
                
                if not content.strip():
                     st.error("Empty document content.")
                else:
                    response = requests.post(f"{API_URL}/documents/ingest", params={
                        "content": content,
                        "source": uploaded_file.name
                    })
                    if response.status_code == 200:
                        st.success(f"Ingested! ready for chat")
                    else:
                        st.error("Failed to ingest.")
            except Exception as e:
                st.error(f"Processing error: {e}")

# Main Chat Interface
if st.session_state.conversation_id:
    st.header(f"Chat #{st.session_state.conversation_id} ({st.session_state.mode.upper()})")
    
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("summary"):
                with st.expander("System Summary"):
                    st.info(msg["summary"])

    if prompt := st.chat_input("Type your message..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            mp = st.empty()
            mp.markdown("Thinking...")
            try:
                res = requests.post(f"{API_URL}/conversations/{st.session_state.conversation_id}/messages", json={
                    "message": prompt
                })
                if res.status_code == 200:
                    data = res.json()
                    bot_text = data["response"]
                    summary = data.get("history_summary")
                    mp.markdown(bot_text)
                    st.session_state.messages.append({
                        "role": "assistant", 
                        "content": bot_text,
                        "summary": summary
                    })
                else:
                    mp.error("Error from backend")
            except Exception as e:
                mp.error(f"Conn error: {e}")

else:
    st.info("👈 Select a conversation from history or start a new one to begin.")

