---
name: draft-email-reply
description: Draft a reply to an email in vault/Needs_Action/
---

# Skill: draft-email-reply

## When to Use
Invoke when an email item in Needs_Action needs a reply. Use `/draft-email-reply <file_path>` or let process-inbox call this for email-type items.

## Instructions

1. **Read the email file** at the given path. Extract: from, subject, content.
2. **Read vault/Company_Handbook.md** for tone and communication rules.
3. **Draft a reply:**
   - Match the tone specified in Company_Handbook.md
   - Keep it concise (under 300 words per handbook rules)
   - Address the sender by name if available
   - Include a clear call-to-action or next step
   - Sign off as specified in handbook
4. **Use the `draft_email` MCP tool** to write the draft to vault/Drafts/:
   - to: sender's email address (from "from" field)
   - subject: "Re: <original subject>"
   - body: the drafted reply
5. **Create approval file** in vault/Pending_Approval/ linking to the draft
6. **Log the action** via audit

### Rules
- NEVER use send_email directly — always draft first, then require approval
- If the email is from an unknown contact (not in previous Done emails), flag it explicitly in the approval file
- If the email mentions money, legal terms, or contracts, add ⚠️ SENSITIVE to the approval file
- Always include the original email content in the approval file for context
