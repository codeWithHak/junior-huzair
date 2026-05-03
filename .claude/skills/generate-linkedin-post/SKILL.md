---
name: generate-linkedin-post
description: Generate a LinkedIn post based on business goals and recent activity
---

# Skill: generate-linkedin-post

## When to Use
Invoke to create LinkedIn content for the business. Use `/generate-linkedin-post` or `/generate-linkedin-post <topic>`.

## Instructions

1. **Read context:**
   - `vault/Business_Goals.md` — current objectives, active projects
   - Recent files in `vault/Done/` — what was accomplished recently
   - `vault/Company_Handbook.md` — social media tone guidelines

2. **Generate post content:**
   - Professional tone suitable for LinkedIn
   - 150-300 words (optimal LinkedIn length)
   - Include a hook in the first line (question, bold statement, or statistic)
   - Add 3-5 relevant hashtags
   - Include a call-to-action (comment, share, DM)
   - Tie content to Business_Goals.md themes

3. **Create approval file** in vault/Pending_Approval/:
   ```
   ---
   type: social_post
   platform: linkedin
   status: pending_approval
   created: <timestamp>
   requires_approval: true
   ---
   # LinkedIn Post for Approval

   ## Content
   <the post text>

   ## Hashtags
   <list of hashtags>

   ## To Approve
   Move to vault/Approved/ to post via LinkedIn API
   ```

4. **Log the action** via audit

### Rules
- NEVER post directly — always create approval file first
- Never include confidential business data (revenue numbers, client names) unless explicitly approved
- Keep hashtags relevant — no spam hashtags
- One post per invocation — for campaigns, use /social-campaign (Gold tier)
