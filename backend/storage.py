# backend/storage.py

import json
import os
from typing import List, Dict, Any

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
PROMPTS_PATH = os.path.join(DATA_DIR, "default_prompts.json")
MOCK_INBOX_PATH = os.path.join(DATA_DIR, "mock_inbox.json")
STATE_PATH = os.path.join(DATA_DIR, "processed_state.json")


# ---------- EMAIL & PROMPT STORAGE ----------

def load_mock_inbox(path: str = MOCK_INBOX_PATH) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        emails = json.load(f)
    return emails


def load_prompts(path: str = PROMPTS_PATH) -> Dict[str, str]:
    if not os.path.exists(path):
        return {
            "categorization_prompt": "",
            "action_item_prompt": "",
            "auto_reply_prompt": "",
        }
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_prompts(prompts: Dict[str, str], path: str = PROMPTS_PATH) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(prompts, f, indent=2, ensure_ascii=False)


# ---------- PROCESSED STATE STORAGE ----------

def load_state(path: str = STATE_PATH) -> Dict[str, Any]:
    if not os.path.exists(path):
        return {
            "emails": {},
            "drafts": [],
        }
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(state: Dict[str, Any], path: str = STATE_PATH) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def get_email_state(state: Dict[str, Any], email_id: str) -> Dict[str, Any]:
    return state["emails"].get(email_id, {})


def set_email_state(state: Dict[str, Any], email_id: str, email_state: Dict[str, Any]):
    state["emails"][email_id] = email_state
