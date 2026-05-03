"""Central configuration for Junior Huzair.

Loads environment from .env, exports all vault paths, and ensures
directories exist on import. Every module imports from here.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# === Core Settings ===
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
VAULT_PATH = (PROJECT_ROOT / os.getenv("VAULT_PATH", "./vault")).resolve()
DROP_FOLDER_PATH = (PROJECT_ROOT / os.getenv("DROP_FOLDER_PATH", "./Drop_Folder")).resolve()

# === Vault Subdirectories ===
INBOX_PATH = VAULT_PATH / "Inbox"
NEEDS_ACTION_PATH = VAULT_PATH / "Needs_Action"
PLANS_PATH = VAULT_PATH / "Plans"
DONE_PATH = VAULT_PATH / "Done"
PENDING_APPROVAL_PATH = VAULT_PATH / "Pending_Approval"
APPROVED_PATH = VAULT_PATH / "Approved"
REJECTED_PATH = VAULT_PATH / "Rejected"
LOGS_PATH = VAULT_PATH / "Logs"
BRIEFINGS_PATH = VAULT_PATH / "Briefings"
ACCOUNTING_PATH = VAULT_PATH / "Accounting"
INVOICES_PATH = VAULT_PATH / "Invoices"
DRAFTS_PATH = VAULT_PATH / "Drafts"
IN_PROGRESS_PATH = VAULT_PATH / "In_Progress"
IN_PROGRESS_LOCAL_PATH = IN_PROGRESS_PATH / "local"
IN_PROGRESS_CLOUD_PATH = IN_PROGRESS_PATH / "cloud"
UPDATES_PATH = VAULT_PATH / "Updates"

# === All vault directories (for auto-creation) ===
ALL_VAULT_DIRS = [
    VAULT_PATH,
    INBOX_PATH,
    NEEDS_ACTION_PATH,
    PLANS_PATH,
    DONE_PATH,
    PENDING_APPROVAL_PATH,
    APPROVED_PATH,
    REJECTED_PATH,
    LOGS_PATH,
    BRIEFINGS_PATH,
    ACCOUNTING_PATH,
    INVOICES_PATH,
    DRAFTS_PATH,
    IN_PROGRESS_PATH,
    IN_PROGRESS_LOCAL_PATH,
    IN_PROGRESS_CLOUD_PATH,
    UPDATES_PATH,
]

# === Ensure all directories exist ===
for d in ALL_VAULT_DIRS:
    d.mkdir(parents=True, exist_ok=True)
DROP_FOLDER_PATH.mkdir(parents=True, exist_ok=True)

# === API Keys (loaded but never logged) ===
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GMAIL_CLIENT_ID = os.getenv("GMAIL_CLIENT_ID", "")
GMAIL_CLIENT_SECRET = os.getenv("GMAIL_CLIENT_SECRET", "")
GMAIL_TOKEN_PATH = Path(os.getenv("GMAIL_TOKEN_PATH", "./token.json"))
LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
LINKEDIN_PERSON_URN = os.getenv("LINKEDIN_PERSON_URN", "")
TWITTER_API_KEY = os.getenv("TWITTER_API_KEY", "")
TWITTER_API_SECRET = os.getenv("TWITTER_API_SECRET", "")
TWITTER_ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN", "")
TWITTER_ACCESS_SECRET = os.getenv("TWITTER_ACCESS_SECRET", "")
WHATSAPP_SESSION_PATH = Path(os.getenv("WHATSAPP_SESSION_PATH", "./whatsapp_session"))
ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "junior_huzair")
ODOO_API_KEY = os.getenv("ODOO_API_KEY", "")
ODOO_USERNAME = os.getenv("ODOO_USERNAME", "admin")
FACEBOOK_PAGE_TOKEN = os.getenv("FACEBOOK_PAGE_TOKEN", "")
FACEBOOK_PAGE_ID = os.getenv("FACEBOOK_PAGE_ID", "")
INSTAGRAM_ACCOUNT_ID = os.getenv("INSTAGRAM_ACCOUNT_ID", "")
