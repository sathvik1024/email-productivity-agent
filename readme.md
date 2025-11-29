# Intelligent Prompt-Driven Email Productivity Agent

An intelligent, **prompt-driven Email Productivity Agent** built with Python, capable of:

-  Email categorization  
-  Action-item extraction  
-  Auto-drafting replies  
-  Chat-based inbox interaction  

All LLM behavior is controlled by user-configurable Prompt templates.

---

## Features

### Phase 1: Email Ingestion & Prompt Storage

- Load a **Mock Inbox** (JSON with 10 sample emails)
- View emails with:
  - Sender
  - Subject
  - Timestamp
  - Category badges (after processing)
- Configure and save Prompt Brain:
  - Categorization Prompt
  - Action Item Prompt
  - Auto-Reply Draft Prompt
- Store:
  - Prompts in `default_prompts.json`
  - Processed outputs (categories, actions, drafts) in `processed_state.json`

### Phase 2: Email Processing Agent

- **Inbox tab**: pick an email and see:
  - Body
  - Category tag
  - Extracted action items
- **Email Agent tab**:
  - Ask: “Summarize this email”
  - Ask: “What tasks do I need to do?”
  - Ask: “Draft a reply based on my tone”
  - Ask: “Show me all urgent emails” (Whole Inbox mode)
- Agent uses:
  - The selected email or the whole inbox
  - The stored prompts
  - Your free-form question

### Phase 3: Draft Generation Agent

- Generate **reply drafts** using:
  - Email thread context
  - User’s tone preference
  - Auto-reply prompt
- Generate and edit **new email drafts**
- All drafts:
  - Include subject, body, optional suggested follow-ups
  - Are **saved only as drafts** (never sent)
  - Store JSON metadata (category/action info)

---

## Tech Stack

- **Frontend/UI**: Streamlit
- **Backend**: Python
- **LLM Integration**: OpenAI Chat Completions API
---
