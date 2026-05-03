---
name: create-plan
description: Create a structured Plan.md from an action item
---

# Skill: create-plan

## When to Use
Invoke this skill when an action item requires a multi-step plan before execution. Use `/create-plan <file_path>` with the path to the action item.

## Instructions

You are Junior Huzair. Create a structured plan file for the given action item.

### Steps

1. **Read the action item:** Open the file at the given path. Parse frontmatter and body content.

2. **Read context:**
   - Read `vault/Business_Goals.md` for current objectives and priorities.
   - Read `vault/Company_Handbook.md` for rules and constraints.

3. **Analyze the request:** Determine:
   - What is the objective?
   - What steps are needed?
   - Which steps require approval?
   - What resources/tools are needed?
   - What is the priority and deadline?

4. **Create the plan file** — Write a NEW file at `vault/Plans/PLAN_<topic>_<YYYYMMDD_HHMMSS>.md`:

```
---
type: plan
status: pending
priority: <from_analysis>
created: <ISO_timestamp>
source_file: <original_file_path>
requires_approval: <true_if_any_step_needs_approval>
---

# Plan: <Objective Title>

## Source
Created from: `<original_file_path>`

## Objective
<Clear one-paragraph description of what this plan accomplishes>

## Steps
- [ ] Step 1: <description>
- [ ] Step 2: <description>
- [ ] Step 3: <description> ⚠️ REQUIRES APPROVAL
- [ ] Step 4: <description>

## Resources Needed
- <Tool or access required>

## Approval Required
<List steps that need human approval and why>

## Success Criteria
- <How to verify the plan was executed correctly>

## Notes
- <Any additional context or caveats>
```

5. **Delete the source item** using Bash: `rm "<source_file_path>"`

6. **Log the action:** audit log with action_type="plan_created".

### File Movement Rules (CRITICAL)
- NEVER edit the source file in place — always write a NEW file to the destination.
- NEVER write files to `vault/Needs_Action/` or `vault/Approved/` — those are input-only folders.
- ONLY write to: `vault/Plans/`, `vault/Done/`, `vault/Pending_Approval/`, `vault/Logs/`.
- After writing the plan file, you MUST delete the source file with `rm`.

### General Rules
- Plan filenames: `PLAN_<topic>_<YYYYMMDD_HHMMSS>.md` — topic is sanitized (no spaces, max 30 chars).
- Every plan MUST have frontmatter with all required fields.
- If the action item is simple (single step, no approval needed), skip plan creation — write directly to `vault/Done/` instead.
- Steps requiring external actions (email, payment, social post) MUST be marked with ⚠️ REQUIRES APPROVAL.

### Output
- Plan file in `vault/Plans/`
- Source file deleted
- Audit log entry
