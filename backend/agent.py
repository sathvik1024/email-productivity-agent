# backend/agent.py

import json
from typing import Dict, Any, List, Optional

from .llm_client import LLMClient, build_messages
from .storage import get_email_state, set_email_state, save_state


def run_categorization(
    llm: LLMClient,
    email: Dict[str, Any],
    categorization_prompt: str,
) -> str:
    system_prompt = (
        "You are an intelligent email categorization agent. "
        "Strictly follow the user's categorization instructions."
    )

    user_prompt = f"""
EMAIL:
From: {email.get('sender')}
Subject: {email.get('subject')}
Body:
{email.get('body')}

CATEGORIZATION INSTRUCTIONS:
{categorization_prompt}

Return ONLY the category label as a short phrase.
"""

    messages = build_messages(system_prompt, user_prompt)
    category = llm.chat(messages).strip()
    return category


def run_action_extraction(
    llm: LLMClient,
    email: Dict[str, Any],
    action_item_prompt: str,
) -> List[Dict[str, Any]]:
    system_prompt = (
        "You are an assistant that extracts structured tasks from emails. "
        "Always respond with valid JSON as instructed."
    )

    user_prompt = f"""
EMAIL:
From: {email.get('sender')}
Subject: {email.get('subject')}
Body:
{email.get('body')}

ACTION EXTRACTION INSTRUCTIONS:
{action_item_prompt}
"""

    messages = build_messages(system_prompt, user_prompt)
    raw = llm.chat(messages)

    # Try to parse JSON; fallback to wrapping as a string if it fails
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            return [data]
        elif isinstance(data, list):
            return data
        else:
            return [{"task": str(data), "deadline": ""}]
    except Exception:
        return [{"task": raw, "deadline": ""}]


def summarize_email(
    llm: LLMClient,
    email: Dict[str, Any],
    user_query: str,
    prompts: Dict[str, str],
) -> str:
    system_prompt = (
        "You are an email summarization assistant. "
        "Provide clear, concise summaries tailored to the user's query."
    )

    user_prompt = f"""
EMAIL:
From: {email.get('sender')}
Subject: {email.get('subject')}
Body:
{email.get('body')}

USER REQUEST:
{user_query}

Prompt Brain (for context):
- Categorization Prompt: {prompts.get("categorization_prompt")}
- Action Item Prompt: {prompts.get("action_item_prompt")}
- Auto-Reply Prompt: {prompts.get("auto_reply_prompt")}
"""

    messages = build_messages(system_prompt, user_prompt)
    return llm.chat(messages)


def draft_reply(
    llm: LLMClient,
    email: Dict[str, Any],
    prompts: Dict[str, str],
    user_tone: str = "professional and polite",
) -> Dict[str, Any]:
    system_prompt = (
        "You are an email drafting assistant. You never send emails, "
        "you only draft them. Drafts must be clear and editable."
    )

    auto_reply_prompt = prompts.get("auto_reply_prompt", "")

    user_prompt = f"""
EMAIL THREAD CONTEXT:
From: {email.get('sender')}
Subject: {email.get('subject')}
Body:
{email.get('body')}

USER TONE PREFERENCE:
{user_tone}

AUTO-REPLY PROMPT:
{auto_reply_prompt}

OUTPUT FORMAT:
Return a JSON object with keys:
- subject: string
- body: string
- suggested_follow_ups: [string]
"""

    messages = build_messages(system_prompt, user_prompt)
    raw = llm.chat(messages)

    try:
        data = json.loads(raw)
    except Exception:
        # Fallback if model didn't return valid JSON
        data = {
            "subject": f"Re: {email.get('subject')}",
            "body": raw,
            "suggested_follow_ups": [],
        }

    # Ensure mandatory keys
    data.setdefault("subject", f"Re: {email.get('subject')}")
    data.setdefault("body", "")
    data.setdefault("suggested_follow_ups", [])
    return data


def inbox_query(
    llm: LLMClient,
    emails: List[Dict[str, Any]],
    prompts: Dict[str, str],
    user_query: str,
) -> str:
    system_prompt = (
        "You are an intelligent Email Productivity Agent. "
        "You can search, filter and summarize the inbox. "
        "Use the prompt brain configuration to guide your behavior."
    )

    # Concatenate email summaries
    emails_text = ""
    for e in emails:
        emails_text += (
            f"[ID: {e.get('id')}] From: {e.get('sender')}, "
            f"Subject: {e.get('subject')}, Time: {e.get('timestamp')}\n"
            f"Body: {e.get('body')[:500]}...\n\n"
        )

    user_prompt = f"""
INBOX SNAPSHOT:
{emails_text}

PROMPT BRAIN:
- Categorization: {prompts.get("categorization_prompt")}
- Action Items: {prompts.get("action_item_prompt")}
- Auto-Reply: {prompts.get("auto_reply_prompt")}

USER REQUEST ABOUT INBOX:
{user_query}

Respond clearly. If user asks for urgent/important emails, list their IDs.
"""

    messages = build_messages(system_prompt, user_prompt)
    return llm.chat(messages)


def process_inbox(
    llm: LLMClient,
    emails: List[Dict[str, Any]],
    prompts: Dict[str, str],
    state: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Pipeline:
      1. For each email, run categorization
      2. Run action item extraction
      3. Save into state
    """
    for email in emails:
        email_id = str(email["id"])
        email_state = get_email_state(state, email_id)

        category = run_categorization(llm, email, prompts["categorization_prompt"])
        actions = run_action_extraction(llm, email, prompts["action_item_prompt"])

        email_state["category"] = category
        email_state["actions"] = actions
        set_email_state(state, email_id, email_state)

    save_state(state)
    return state


def create_draft(
    state: Dict[str, Any],
    email: Optional[Dict[str, Any]],
    draft_data: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Stores a draft (reply or new email) into state["drafts"].
    """
    draft_entry = {
        "id": len(state.get("drafts", [])) + 1,
        "email_context_id": email.get("id") if email else None,
        "subject": draft_data.get("subject", ""),
        "body": draft_data.get("body", ""),
        "suggested_follow_ups": draft_data.get("suggested_follow_ups", []),
        "metadata": {
            "category": draft_data.get("category"),
            "actions": draft_data.get("actions"),
        },
    }

    state.setdefault("drafts", [])
    state["drafts"].append(draft_entry)
    save_state(state)
    return draft_entry
