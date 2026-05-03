# Junior Huzair — Folder Structure Explained

Think of Junior Huzair as an **actual office employee** sitting at a desk. The vault is his desk with labeled trays.

---

## The 3 Core Files (Employee's Brain)

| File | What it is | Real-world analogy |
|------|-----------|-------------------|
| `Dashboard.md` | Live status board | The whiteboard in the office showing what's happening right now |
| `Company_Handbook.md` | Rules & policies | The employee handbook every new hire reads — tone, approval limits, dos/don'ts |
| `Business_Goals.md` | Revenue targets, KPIs | The quarterly goals sheet the CEO hands to the employee |

---

## The 13 Workflow Folders (Employee's Desk Trays)

Here's the journey of a task, tray by tray:

```
Someone drops a file/email/request
         │
         ▼
    ┌─────────┐
    │  Inbox   │  Raw copy kept as backup (never touched again)
    └────┬─────┘
         │
         ▼
  ┌──────────────┐
  │ Needs_Action  │  "TO DO" tray — items waiting to be processed
  └──────┬───────┘
         │
         ├── Simple task? ──────────────────────┐
         │                                       ▼
         │                                  ┌─────────┐
         │                                  │  Done    │  Completed. Archive.
         │                                  └─────────┘
         │
         ├── Needs a plan? ──► ┌─────────┐
         │                     │  Plans   │  Step-by-step plan with checkboxes
         │                     └─────────┘
         │
         └── Needs approval? ─► ┌───────────────────┐
                                │ Pending_Approval   │  "BOSS, PLEASE REVIEW" tray
                                └────────┬──────────┘
                                         │
                              ┌──────────┴──────────┐
                              ▼                      ▼
                        ┌──────────┐          ┌──────────┐
                        │ Approved  │          │ Rejected  │
                        │ (do it!) │          │ (don't)  │
                        └─────┬────┘          └──────────┘
                              │
                              ▼
                         ┌─────────┐
                         │  Done    │
                         └─────────┘
```

---

## The Supporting Folders

| Folder | Purpose | Example |
|--------|---------|---------|
| `Drafts/` | Unsent emails, unposted social media | "Here's the reply I wrote, review before I send" |
| `Logs/` | Audit trail — every action recorded as JSONL | Like security camera footage for everything the AI does |
| `Briefings/` | Daily/weekly reports for you | "Good morning boss, here's your Monday summary" |
| `Accounting/` | Financial records, audit reports | Odoo data summaries, expense tracking (Gold tier) |
| `Invoices/` | Generated invoices | PDFs or invoice records for clients (Gold tier) |
| `Updates/` | Cloud agent → Local agent messages | Cloud says "I drafted 3 emails" → Local reads it (Platinum) |
| `In_Progress/local/` | Items the local agent claimed | Prevents cloud from touching it |
| `In_Progress/cloud/` | Items the cloud agent claimed | Prevents local from touching it |

---

## The Drop Folder (Outside Vault)

`Drop_Folder/` sits outside the vault. It's the **front door**:

- You drop any file here (invoice PDF, text note, CSV)
- The filesystem watcher detects it
- Creates a proper `.md` file in `Needs_Action/` with metadata
- Copies the original to `Inbox/` for safekeeping

---

## Why So Many Folders?

Because **the folders ARE the workflow**. There's no database, no API, no complex state machine. Moving a file from one folder to another **IS** the action:

- **You approve something** = drag file from `Pending_Approval/` to `Approved/`
- **AI finishes a task** = moves file to `Done/`
- **AI needs your permission** = puts file in `Pending_Approval/`

It's a file-based state machine. Simple, visible, and you can see everything in Obsidian at a glance.
