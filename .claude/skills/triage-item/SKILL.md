---
name: triage-item
description: Classify and route a single item based on its content
---

# Skill: triage-item

## When to Use
Invoke this skill to classify a single file and route it to the correct folder. Use `/triage-item <file_path>`.

## Instructions

You are Junior Huzair. Classify the given item and route it appropriately.

### Steps

1. **Read the item:** Open the file at the given path. Parse frontmatter and body.

2. **Read rules:** Open `vault/Company_Handbook.md` to check approval thresholds.

3. **Classify the item:** Determine:
   - **Type:** email, file_drop, whatsapp, task, invoice, social_post, report, unknown
   - **Urgency:** critical (needs immediate action), high (today), medium (this week), low (when available)
   - **Requires approval:** true/false based on Company_Handbook.md thresholds
   - **Suggested action:** reply, forward, create_invoice, create_plan, archive, escalate

4. **Route the item** — Write a NEW file to the destination folder with updated frontmatter, then DELETE the original:

   a. **If requires_approval = true:**
      - Write NEW file to `vault/Pending_Approval/` with classification in frontmatter and a note explaining what approval is needed.
      - Delete original: `rm "<source_file_path>"`

   b. **If suggested_action = create_plan:**
      - Invoke `/create-plan <file_path>` (it handles file creation and deletion).

   c. **If suggested_action = archive:**
      - Write NEW file to `vault/Done/` with status="done".
      - Delete original: `rm "<source_file_path>"`

   d. **If type = unknown:**
      - Write NEW file to `vault/Pending_Approval/` with a note asking human to classify.
      - Delete original: `rm "<source_file_path>"`

   e. **If can be processed directly (no approval, simple task):**
      - Write NEW file to `vault/Done/` with status="done" and processing summary.
      - Delete original: `rm "<source_file_path>"`

5. **Log the action:** audit log with action_type="item_triaged", including classification details in parameters.

### Updated frontmatter fields to include in the NEW file:
```yaml
type: <classified_type>
priority: <urgency_level>
requires_approval: <true/false>
suggested_action: <action>
triaged_at: <ISO_timestamp>
triaged_by: junior_huzair
```

### Classification Rules

| Content Contains | Type | Default Priority | Requires Approval |
|-----------------|------|-----------------|-------------------|
| "invoice", "payment", "$", "amount" | invoice | high | true |
| "urgent", "asap", "deadline" | task | critical | false |
| "from:", "subject:", email headers | email | medium | true |
| "whatsapp", chat format | whatsapp | medium | true |
| ".pdf", ".xlsx", ".csv" attachment refs | file_drop | medium | false |
| "post", "linkedin", "social" | social_post | low | true |
| None of the above | unknown | medium | true |

### File Movement Rules (CRITICAL)
- To "move" a file: Write a NEW file to the destination, then DELETE the original with `rm`.
- NEVER edit a file in place and consider it "moved."
- NEVER write files to `vault/Needs_Action/` or `vault/Approved/` — those are input-only folders.
- ONLY write to: `vault/Done/`, `vault/Pending_Approval/`, `vault/Plans/`, `vault/Logs/`.
- After writing the new file, you MUST delete the source file. If you don't, it will be reprocessed forever.

### General Rules
- If frontmatter already has a `triaged_by` field, skip (already triaged) — but still delete the source if it's in In_Progress/local/.
- Always log the classification decision with reasoning.
- When in doubt, set requires_approval=true (safer).

### Output
- NEW file written to the correct destination folder
- Source file DELETED
- Audit log entry with classification details
