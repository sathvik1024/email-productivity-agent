import os
from typing import Dict, Any, List, Optional

import streamlit as st

from backend.llm_client import LLMClient
from backend.storage import (
    load_mock_inbox,
    load_prompts,
    save_prompts,
    load_state,
    save_state,
    get_email_state,
)
from backend.agent import (
    process_inbox,
    summarize_email,
    draft_reply,
    inbox_query,
    create_draft,
)



def init_session_state():
    if "emails" not in st.session_state:
        st.session_state.emails = []
    if "prompts" not in st.session_state:
        st.session_state.prompts = load_prompts()
    if "state" not in st.session_state:
        st.session_state.state = load_state()
    if "selected_email_id" not in st.session_state:
        st.session_state.selected_email_id = None
    if "llm_model" not in st.session_state:
        st.session_state.llm_model = "llama-3.3-70b-versatile"


init_session_state()


def get_llm_client() -> LLMClient:
    return LLMClient(model=st.session_state.llm_model)


# ---------- UI ----------

def render_email_badge(category: Optional[str]) -> str:
    if not category:
        return '<span style="background-color:#EEE;padding:3px 8px;border-radius:10px;">Unprocessed</span>'
    color_map = {
        "Important": "#ff4b4b",
        "Newsletter": "#4b7cff",
        "Spam": "#a3a3a3",
        "To-Do": "#22c55e",
    }
    color = color_map.get(category, "#6366f1")
    return f'<span style="background-color:{color};color:white;padding:3px 8px;border-radius:10px;font-size:11px;">{category}</span>'


def find_email_by_id(email_id: Optional[int]) -> Optional[Dict[str, Any]]:
    if email_id is None:
        return None
    for e in st.session_state.emails:
        if e["id"] == email_id:
            return e
    return None



with st.sidebar:
    st.title(" Email Agent")

    st.markdown("**Inbox Controls**")
    if st.button("Load Mock Inbox"):
        st.session_state.emails = load_mock_inbox()
        st.success("Mock inbox loaded with sample emails.")

    if st.session_state.emails:
        if st.button("Run Processing (Categorization + Actions)"):
            llm = get_llm_client()
            with st.spinner("Processing emails with LLM..."):
                try:
                    st.session_state.state = process_inbox(
                        llm,
                        st.session_state.emails,
                        st.session_state.prompts,
                        st.session_state.state,
                    )
                    st.success("Emails processed successfully.")
                except Exception as e:
                    st.error(f"Error while processing emails: {e}")

    st.markdown("---")
    st.markdown("**Model Settings**")
    st.session_state.llm_model = st.selectbox(
        "LLM Model",
        options=[
        "llama-3.3-70b-versatile",
        "llama3-70b-8192"
        ],
        index=0,
        #help="Change model as per your API access.",
    )



# ---------- MAIN  ----------

st.title("Intelligent Prompt-Driven Email Productivity Agent")

tabs = st.tabs(["📥 Inbox", "🤖 Email Agent", "📝 Drafts", "🧠 Prompt Brain"])


# ---------- TAB 1 ----------

with tabs[0]:
    st.subheader("Inbox")

    if not st.session_state.emails:
        st.info("No emails loaded yet.")
    else:
        # list
        cols = st.columns([3, 5, 3, 2])
        cols[0].markdown("**From**")
        cols[1].markdown("**Subject**")
        cols[2].markdown("**Time**")
        cols[3].markdown("**Category**")

        for e in st.session_state.emails:
            email_state = get_email_state(st.session_state.state, str(e["id"]))
            category = email_state.get("category")
            cat_badge = render_email_badge(category)

            c1, c2, c3, c4 = st.columns([3, 5, 3, 2])
            if c1.button(e["sender"], key=f"sel_{e['id']}"):
                st.session_state.selected_email_id = e["id"]
            c2.write(e["subject"])
            c3.write(e["timestamp"])
            c4.markdown(cat_badge, unsafe_allow_html=True)

        st.markdown("---")
        selected_email = find_email_by_id(st.session_state.selected_email_id)
        if selected_email:
            st.markdown("###  Selected Email")
            st.write(f"**From:** {selected_email['sender']}")
            st.write(f"**Subject:** {selected_email['subject']}")
            st.write(f"**Time:** {selected_email['timestamp']}")
            st.text_area(
                "Body",
                value=selected_email["body"],
                height=200,
                disabled=True,
            )

            email_state = get_email_state(
                st.session_state.state, str(selected_email["id"])
            )
            st.markdown("#### Category & Actions")
            st.markdown(
                f"Category: {render_email_badge(email_state.get('category'))}",
                unsafe_allow_html=True,
            )

            actions = email_state.get("actions", [])
            if actions:
                for i, act in enumerate(actions, start=1):
                    st.markdown(f"- **Task {i}:** {act.get('task')}")
                    if act.get("deadline"):
                        st.markdown(f"  - Deadline: `{act['deadline']}`")
            else:
                st.write("_No tasks extracted yet or processing not run._")


# ---------- TAB 2 ----------

with tabs[1]:
    st.subheader("Email Agent ")

    if not st.session_state.emails:
        st.info("Load emails.")
    else:
        st.markdown("Select context:")
        context_type = st.radio(
            "Context Type",
            options=["Selected Email", "Whole Inbox"],
            horizontal=True,
        )

        selected_email = find_email_by_id(st.session_state.selected_email_id)
        if context_type == "Selected Email" and not selected_email:
            st.warning(
                "No email selected. Go to Inbox tab and click on a sender to select an email."
            )
        else:
            user_query = st.text_area(
                "Ask the agent something...",
                placeholder=(
                ),
                height=150,
            )

            if st.button("Ask Agent"):
                if not user_query.strip():
                    st.error("Please enter a question.")
                else:
                    llm = get_llm_client()
                    try:
                        with st.spinner("Agent thinking..."):
                            if context_type == "Selected Email":
                                answer = summarize_email(
                                    llm,
                                    selected_email,
                                    user_query,
                                    st.session_state.prompts,
                                )
                            else:
                                answer = inbox_query(
                                    llm,
                                    st.session_state.emails,
                                    st.session_state.prompts,
                                    user_query,
                                )
                        st.markdown("#### Agent Response")
                        st.write(answer)
                    except Exception as e:
                        st.error(f"Error in agent interaction: {e}")


# ---------- TAB 3 ----------

with tabs[2]:
    st.subheader("Draft Generation Agent")

    if not st.session_state.emails:
        st.info("Load emails.")
    else:
        mode = st.radio(
            "Draft Type",
            options=["Reply to Selected Email", "New Email Draft"],
            horizontal=True,
        )

        llm = get_llm_client()
        selected_email = find_email_by_id(st.session_state.selected_email_id)

        if mode == "Reply to Selected Email" and not selected_email:
            st.warning(
                "No email selected to reply. Go to Inbox tab and click on a sender."
            )
        else:
            tone = st.selectbox(
                "Reply Tone",
                options=[
                    "professional and polite",
                    "casual but respectful",
                    "formal ",
                ],
                index=0,
            )

            if mode == "Reply to Selected Email":
                if st.button("Generate Reply Draft"):
                    try:
                        with st.spinner("Drafting reply..."):
                            draft_data = draft_reply(
                                llm, selected_email, st.session_state.prompts, tone
                            )
                            draft_entry = create_draft(
                                st.session_state.state, selected_email, draft_data
                            )
                        st.success("Draft created and saved (not sent).")
                        st.session_state.last_created_draft = draft_entry["id"]
                    except Exception as e:
                        st.error(f"Error while drafting reply: {e}")
            else:
                # New email draft
                new_subject = st.text_input("Subject", "")
                new_body = st.text_area("Body (start typing, agent can help later)", "")

                if st.button("Save New Draft"):
                    draft_data = {
                        "subject": new_subject,
                        "body": new_body,
                        "suggested_follow_ups": [],
                    }
                    try:
                        draft_entry = create_draft(
                            st.session_state.state, None, draft_data
                        )
                        st.success("New draft saved (not sent).")
                        st.session_state.last_created_draft = draft_entry["id"]
                    except Exception as e:
                        st.error(f"Error while saving draft: {e}")

        st.markdown("---")
        st.markdown("### Saved Drafts")

        drafts = st.session_state.state.get("drafts", [])
        if not drafts:
            st.info("No drafts saved yet.")
        else:
            draft_ids = [d["id"] for d in drafts]
            draft_labels = [f"Draft #{d['id']}: {d['subject']}" for d in drafts]
            selected_idx = st.selectbox(
                "Select a draft to view/edit",
                options=list(range(len(drafts))),
                format_func=lambda i: draft_labels[i],
            )
            draft = drafts[selected_idx]

            # Editable fields
            edited_subject = st.text_input("Draft Subject", value=draft["subject"])
            edited_body = st.text_area("Draft Body", value=draft["body"], height=200)

            # Simple follow-up editing as comma-separated list
            followups_str = ", ".join(draft.get("suggested_follow_ups", []))
            edited_followups = st.text_input(
                "Suggested Follow-Ups (comma separated)",
                value=followups_str,
            )

            if st.button("Save Changes to Draft"):
                draft["subject"] = edited_subject
                draft["body"] = edited_body
                draft["suggested_follow_ups"] = [
                    s.strip() for s in edited_followups.split(",") if s.strip()
                ]
                save_state(st.session_state.state)
                st.success("Draft updated.")

            st.markdown("#### Draft Metadata (read-only)")
            st.json(draft.get("metadata", {}))


# ---------- TAB 4 ----------

with tabs[3]:
    st.subheader("Prompt Brain Configuration")

    prompts = st.session_state.prompts

    st.markdown("Customize how the agent behaves by editing these prompts.")

    categorization_prompt = st.text_area(
        "Categorization Prompt",
        value=prompts.get("categorization_prompt", ""),
        height=180,
    )

    action_item_prompt = st.text_area(
        "Action Item Extraction Prompt",
        value=prompts.get("action_item_prompt", ""),
        height=180,
    )

    auto_reply_prompt = st.text_area(
        "Auto-Reply Draft Prompt",
        value=prompts.get("auto_reply_prompt", ""),
        height=220,
    )

    if st.button("Save Prompt Configuration"):
        st.session_state.prompts = {
            "categorization_prompt": categorization_prompt,
            "action_item_prompt": action_item_prompt,
            "auto_reply_prompt": auto_reply_prompt,
        }
        save_prompts(st.session_state.prompts)
        st.success("Prompt configuration saved. Future LLM  will use these prompts.")

    st.markdown("---")

