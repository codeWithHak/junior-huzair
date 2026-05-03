---
name: process-approved
description: Execute an approved action via the appropriate MCP tool
---

# Skill: process-approved

## When to Use
Invoke when items in vault/Approved/ need to be executed. The orchestrator calls this automatically.

## Instructions

1. **Read the approved file.** Parse frontmatter to determine:
   - `type`: What kind of action (email_draft, social_post, invoice, task, etc.)
   - `action`: What to do (send_email, post_to_linkedin, post_to_twitter, etc.)

2. **Execute based on type:**

   **If type = email_draft:**
   - Read the draft content from the file
   - Extract to, subject, body fields
   - Call `send_email` MCP tool
   - Move file to vault/Done/

   **If type = social_post and platform = linkedin:**
   - Extract content from the file
   - Call `post_to_linkedin` MCP tool
   - Move file to vault/Done/

   **If type = social_post and platform = twitter:**
   - Extract content from the file
   - Call `post_to_twitter` MCP tool
   - Move file to vault/Done/

   **If type = unknown or unsupported:**
   - Log a warning
   - Move file back to vault/Needs_Action/ with a note

3. **Update Dashboard** via /update-dashboard skill
4. **Log all actions** via audit with approval_status="approved"

### Rules
- ALWAYS check DRY_RUN before executing external actions
- If an MCP tool call fails, move the file to vault/Needs_Action/ (not Done) with error details in frontmatter
- Never modify the original approval content — append execution notes at the bottom
- Log both the execution attempt and the result
