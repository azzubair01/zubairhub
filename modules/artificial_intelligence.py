import streamlit as st

from modules.styles import render_empty_state, render_footer, render_page_header
from modules.utils.generative_ai import (
    DEFAULT_MODEL,
    generate_response,
    is_api_key_configured,
)
from modules.utils.security import safe_load_image

MAX_CHAT_MESSAGES = 40


def _render_chat_tab(selected_model: str) -> None:
    if "ai_chat_history" not in st.session_state:
        st.session_state.ai_chat_history = []

    top_left, top_right = st.columns([3, 1], vertical_alignment="center")
    with top_left:
        st.caption(f"Active model: `{selected_model}` · Supports text and optional image attachment.")
    with top_right:
        if st.button(
            "Clear chat",
            icon=":material/delete_sweep:",
            width="stretch",
            disabled=not st.session_state.ai_chat_history,
        ):
            st.session_state.ai_chat_history = []
            st.toast("Conversation cleared", icon=":material/check_circle:")
            st.rerun()

    with st.expander("Attach an image to your next message (optional)", icon=":material/image:"):
        chat_image_file = st.file_uploader(
            "Upload image for multimodal chat",
            type=["png", "jpg", "jpeg", "webp"],
            key="ai_chat_image_uploader",
            label_visibility="collapsed",
        )
        chat_image = None
        if chat_image_file is not None:
            try:
                chat_image = safe_load_image(chat_image_file, max_dim=1600)
                st.image(chat_image, caption="Attached image", width=320)
            except Exception:
                st.error("Could not decode the uploaded image. Please try a valid PNG/JPG file.")

    if not st.session_state.ai_chat_history:
        render_empty_state(
            "Start a conversation",
            "Ask a question below, attach a screenshot or photo above, or switch to the RACE Builder tab for structured prompting.",
        )
    else:
        for msg in st.session_state.ai_chat_history:
            with st.chat_message(msg["role"]):
                if msg.get("has_image"):
                    st.badge("Image attached", icon=":material/image:", color="primary")
                st.markdown(msg["content"])

    user_prompt = st.chat_input("Ask Gemini anything...", max_chars=4000)
    if user_prompt:
        st.session_state.ai_chat_history.append({
            "role": "user",
            "content": user_prompt,
            "has_image": chat_image is not None,
        })
        # Bound session history to prevent unbounded memory growth
        if len(st.session_state.ai_chat_history) > MAX_CHAT_MESSAGES:
            st.session_state.ai_chat_history = st.session_state.ai_chat_history[-MAX_CHAT_MESSAGES:]

        with st.chat_message("user"):
            if chat_image is not None:
                st.badge("Image attached", icon=":material/image:", color="primary")
            st.markdown(user_prompt)

        # Build concise multi-turn context from recent history
        recent_turns = st.session_state.ai_chat_history[-6:-1]
        if recent_turns:
            context_lines = [
                f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content'][:1500]}"
                for m in recent_turns
            ]
            composed_prompt = (
                "Conversation so far:\n"
                + "\n".join(context_lines)
                + f"\n\nCurrent User Message:\n{user_prompt}"
            )
        else:
            composed_prompt = user_prompt

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                reply = generate_response(
                    composed_prompt,
                    images=chat_image,
                    model_name=selected_model,
                    use_cache=False,
                )
            st.markdown(reply)

        st.session_state.ai_chat_history.append({
            "role": "assistant",
            "content": reply,
        })
        if len(st.session_state.ai_chat_history) > MAX_CHAT_MESSAGES:
            st.session_state.ai_chat_history = st.session_state.ai_chat_history[-MAX_CHAT_MESSAGES:]


def _render_race_tab(selected_model: str) -> None:
    st.caption(
        "Structure high-signal prompts using **R**ole, **A**ction, **C**ontext, and **E**xpectation."
    )

    col_left, col_right = st.columns([1.15, 1], gap="large")

    with col_left:
        with st.card(label="RACE Prompt Builder", icon=":material/tune:", border=True):
            role = st.text_input(
                "Role — Who should the AI act as?",
                value="An expert data scientist and educator",
                max_chars=300,
                key="race_role",
            )
            action = st.text_input(
                "Action — What should it do?",
                value="Explain the concept of generative AI",
                max_chars=500,
                key="race_action",
            )
            context = st.text_area(
                "Context — Background details",
                value="The reader is a beginner interested in practical real-world applications.",
                height=90,
                max_chars=2000,
                key="race_context",
            )
            expectation = st.text_area(
                "Expectation — Output format & tone",
                value="Provide a concise, structured explanation with 3 concrete examples.",
                height=90,
                max_chars=1500,
                key="race_expectation",
            )

            uploaded_image = st.file_uploader(
                "Optional reference image",
                type=["png", "jpg", "jpeg", "webp"],
                key="race_image_uploader",
            )

            generate_clicked = st.button(
                "Generate Response",
                type="primary",
                icon=":material/auto_awesome:",
                width="stretch",
            )

    full_prompt = (
        f"Role: {role}\n"
        f"Action: {action}\n"
        f"Context: {context}\n"
        f"Expectation: {expectation}"
    )

    with col_right:
        with st.card(label="Preview & Output", icon=":material/preview:", border=True):
            with st.expander("View constructed prompt", expanded=False):
                st.code(full_prompt, language="markdown")

            image = None
            if uploaded_image is not None:
                try:
                    image = safe_load_image(uploaded_image, max_dim=1600)
                    st.image(image, caption="Reference image", width="stretch")
                except Exception:
                    st.error("Could not decode the uploaded image. Please try a valid PNG/JPG file.")

            if generate_clicked:
                if not full_prompt.strip():
                    st.warning("Please fill in the prompt fields first.")
                else:
                    with st.status("Generating Gemini response...", expanded=True) as status:
                        response_text = generate_response(
                            full_prompt,
                            image,
                            model_name=selected_model,
                            use_cache=(image is None),
                        )
                        st.session_state["race_last_response"] = response_text
                        if response_text.startswith("Error:"):
                            status.update(label="Generation failed", state="error")
                        else:
                            status.update(label="Response ready", state="complete")

            last_resp = st.session_state.get("race_last_response")
            if last_resp:
                st.markdown(last_resp)
            else:
                render_empty_state(
                    "Ready to generate",
                    "Configure your RACE parameters on the left and click Generate Response.",
                )


def generative_ai() -> None:
    """Streamlit interface for multimodal Gemini chat and RACE prompt generation."""
    render_page_header(
        title="Generative AI Studio",
        subtitle="Converse with Google Gemini using text or images, or engineer structured prompts with the RACE framework.",
        tags=["Google Gemini", "Multimodal", "RACE Framework"],
    )

    if not is_api_key_configured():
        st.warning(
            "**GEMINI_API_KEY is not configured.** Add `GEMINI_API_KEY` to Streamlit Cloud "
            "**App Settings → Secrets**, `.env`, or supply your own session key in the sidebar.",
            icon=":material/key:",
        )

    selected_model = st.session_state.get("selected_model", DEFAULT_MODEL)

    tab_chat, tab_race = st.tabs([
        ":material/chat: Interactive Chat",
        ":material/tune: RACE Prompt Builder",
    ])

    with tab_chat:
        _render_chat_tab(selected_model)

    with tab_race:
        _render_race_tab(selected_model)

    render_footer(
        left_text="Powered by Google GenAI SDK",
        source_label="Google AI Studio",
        source_url="https://aistudio.google.com/",
    )