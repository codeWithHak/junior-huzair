# Digital FTE (AI Employee) - Step-by-Step Implementation Plan

**Project:** Personal AI Employee Hackathon 2026  
**Goal:** Build an autonomous Digital FTE that manages personal and business affairs 24/7  
**Architecture:** Local-first, agent-driven, human-in-the-loop  
**Primary Tools:** Claude Code (reasoning), Obsidian (memory/GUI), Python Watchers (senses), MCP Servers (hands)

---

## Phase Overview

| Tier | Estimated Time | Outcome |
|------|---------------|---------|
| **Bronze** | 8-12 hours | Foundation: One watcher + Claude reading vault |
| **Silver** | 20-30 hours | Functional Assistant: Multiple watchers + MCP + HITL |
| **Gold** | 40+ hours | Autonomous Employee: Odoo + Social Media + CEO Briefing |
| **Platinum** | 60+ hours | Production: Cloud deployment + multi-agent sync |

---

## Phase 1: Environment Setup (Prerequisites)

**Estimated Time:** 2-3 hours

### Step 1.1: Install Required Software

```bash
# Verify/install Claude Code
claude --version
# If not installed: npm install -g @anthropic/claude-code

# Verify/install Python 3.13+
python3 --version

# Verify/install Node.js v24+ LTS
node --version

# Install PM2 for process management (recommended)
npm install -g pm2
```

### Step 1.2: Create Obsidian Vault Structure

```
AI_Employee_Vault/
├── Inbox/
├── Needs_Action/
├── Plans/
├── Done/
├── Pending_Approval/
├── Approved/
├── Rejected/
├── Logs/
├── Briefings/
├── Accounting/
├── Invoices/
├── Updates/ (for Cloud/Local sync)
├── In_Progress/ (for claim-by-move rule)
├── Dashboard.md
├── Company_Handbook.md
├── Business_Goals.md
└── .gitignore
```

### Step 1.3: Create .env File (Never Commit)

```bash
# .env - Add to .gitignore immediately
GMAIL_CLIENT_ID=your_client_id
GMAIL_CLIENT_SECRET=your_client_secret
BANK_API_TOKEN=your_token
WHATSAPP_SESSION_PATH=/secure/path/session
DEV_MODE=true
DRY_RUN=true
```

### Step 1.4: Set Up UV Python Project

```bash
cd AI_Employee_Vault
uv init
uv add google-api-python-client google-auth-httplib2 google-auth-oauthlib
uv add playwright
uv add watchdog
uv add requests
uv add python-dotenv
```

---

## Phase 2: Bronze Tier - Foundation (8-12 hours)

### Step 2.1: Create Core Documents

#### Dashboard.md
```markdown
---
last_updated: 2026-01-07
status: active
---

# Business Dashboard

## Quick Stats
- **Bank Balance:** $X,XXX
- **Pending Messages:** 0
- **Active Projects:** 0

## Recent Activity
- [Timestamp] System initialized

## Pending Approvals
None

## Today's Priorities
- [ ] Review pending items in /Needs_Action
```

#### Company_Handbook.md
```markdown
---
version: 1.0
last_updated: 2026-01-07
---

# Company Handbook - Rules of Engagement

## Communication Rules
- Always be polite and professional on WhatsApp
- Response time target: < 24 hours
- Flag urgent messages immediately

## Financial Rules
- Flag any payment over $500 for approval
- Never auto-approve payments to new recipients
- Log all transactions same day

## Approval Thresholds
| Action | Auto-Approve | Require Approval |
|--------|-------------|------------------|
| Email replies | Known contacts | New contacts, bulk |
| Payments | < $50 recurring | All new payees, > $100 |
| Social media | Scheduled posts | Replies, DMs |
```

#### Business_Goals.md
```markdown
---
last_updated: 2026-01-07
review_frequency: weekly
---

# Q1 2026 Objectives

## Revenue Target
- Monthly goal: $10,000
- Current MTD: $4,500

## Key Metrics to Track
| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Client response time | < 24 hours | > 48 hours |
| Invoice payment rate | > 90% | < 80% |
| Software costs | < $500/month | > $600/month |

## Active Projects
1. Project Alpha - Due Jan 15 - Budget $2,000
2. Project Beta - Due Jan 30 - Budget $3,500
```

### Step 2.2: Build Base Watcher Template

**File:** `watchers/base_watcher.py`

```python
import time
import logging
from pathlib import Path
from abc import ABC, abstractmethod
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

class BaseWatcher(ABC):
    def __init__(self, vault_path: str, check_interval: int = 60):
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / 'Needs_Action'
        self.check_interval = check_interval
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Ensure directories exist
        self.needs_action.mkdir(parents=True, exist_ok=True)
    
    @abstractmethod
    def check_for_updates(self) -> list:
        """Return list of new items to process"""
        pass
    
    @abstractmethod
    def create_action_file(self, item) -> Path:
        """Create .md file in Needs_Action folder"""
        pass
    
    def run(self):
        self.logger.info(f'Starting {self.__class__.__name__}')
        while True:
            try:
                items = self.check_for_updates()
                for item in items:
                    filepath = self.create_action_file(item)
                    self.logger.info(f'Created action file: {filepath}')
            except Exception as e:
                self.logger.error(f'Error in watcher loop: {e}')
            time.sleep(self.check_interval)
```

### Step 2.3: Implement File System Watcher (Simplest to Start)

**File:** `watchers/filesystem_watcher.py`

```python
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from pathlib import Path
import time
from base_watcher import BaseWatcher

class DropFolderHandler(FileSystemEventHandler):
    def __init__(self, needs_action_folder: Path):
        self.needs_action = needs_action_folder
    
    def on_created(self, event):
        if event.is_directory:
            return
        
        source = Path(event.src_path)
        dest = self.needs_action / f'FILE_{source.name}'
        
        # Copy file
        dest.write_bytes(source.read_bytes())
        
        # Create metadata file
        meta_path = dest.with_suffix('.md')
        meta_path.write_text(f'''---
type: file_drop
original_name: {source.name}
size: {source.stat().st_size}
dropped: {time.strftime('%Y-%m-%dT%H:%M:%S')}
status: pending
---

# New File Dropped for Processing

**Original Name:** {source.name}  
**Size:** {source.stat().st_size} bytes  
**Dropped:** {time.strftime('%Y-%m-%d %H:%M:%S')}

## Suggested Actions
- [ ] Review file content
- [ ] Process and categorize
- [ ] Move to appropriate folder
''')
        
        print(f'Processed: {source.name} -> {meta_path}')

class FileSystemWatcher:
    def __init__(self, vault_path: str, watch_path: str):
        self.vault_path = Path(vault_path)
        self.watch_path = Path(watch_path)
        self.needs_action = self.vault_path / 'Needs_Action'
        
    def run(self):
        self.watch_path.mkdir(parents=True, exist_ok=True)
        self.needs_action.mkdir(parents=True, exist_ok=True)
        
        event_handler = DropFolderHandler(self.needs_action)
        observer = Observer()
        observer.schedule(event_handler, str(self.watch_path), recursive=False)
        observer.start()
        
        print(f'Watching {self.watch_path} for new files...')
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            observer.stop()
        observer.join()

if __name__ == '__main__':
    import sys
    vault = sys.argv[1] if len(sys.argv) > 1 else './AI_Employee_Vault'
    watch_folder = sys.argv[2] if len(sys.argv) > 2 else './Drop_Folder'
    
    watcher = FileSystemWatcher(vault, watch_folder)
    watcher.run()
```

### Step 2.4: Test Claude Code Integration

```bash
# Navigate to vault
cd AI_Employee_Vault

# Test Claude can read/write
claude "Read Dashboard.md and summarize the current status"

# Test file creation
claude "Create a test file in Plans/ called TEST_PLAN.md with a sample task list"
```

### Step 2.5: Build Basic Orchestrator

**File:** `orchestrator.py`

```python
#!/usr/bin/env python3
"""
Basic Orchestrator - Monitors folders and triggers Claude processing
"""

import os
import sys
import time
import subprocess
from pathlib import Path
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('orchestrator')

class Orchestrator:
    def __init__(self, vault_path: str):
        self.vault = Path(vault_path)
        self.needs_action = self.vault / 'Needs_Action'
        self.plans = self.vault / 'Plans'
        self.done = self.vault / 'Done'
        self.logs = self.vault / 'Logs'
        
        # Ensure directories exist
        for folder in [self.needs_action, self.plans, self.done, self.logs]:
            folder.mkdir(parents=True, exist_ok=True)
    
    def check_needs_action(self) -> list:
        """Check for new files needing action"""
        files = list(self.needs_action.glob('*.md'))
        return files
    
    def process_with_claude(self, files: list):
        """Trigger Claude to process files"""
        if not files:
            return
        
        logger.info(f'Processing {len(files)} files with Claude Code...')
        
        # Create prompt for Claude
        prompt = f'''I have {len(files)} files in /Needs_Action that need processing.

For each file:
1. Read the content and understand what action is needed
2. Create a Plan.md file in /Plans with specific steps
3. If approval is needed, create a file in /Pending_Approval
4. If no approval needed, take the action and move files to /Done

Files to process:
{chr(10).join([f'- {f.name}' for f in files])}

Start by reading each file and creating a comprehensive plan.
'''
        
        # Log the action
        self.log_action('claude_processing', {
            'files': [f.name for f in files],
            'timestamp': datetime.now().isoformat()
        })
        
        # In Bronze tier, we manually trigger Claude
        # In Silver/Gold, this becomes automated
        logger.info('Files ready for Claude processing:')
        for f in files:
            logger.info(f'  - {f.name}')
        
        # Move processed files marker (Claude will handle actual movement)
        for f in files:
            logger.info(f'Ready: {f.name}')
    
    def log_action(self, action_type: str, details: dict):
        """Log all actions for audit"""
        log_file = self.logs / f'{datetime.now().strftime("%Y-%m-%d")}.json'
        
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'action_type': action_type,
            'actor': 'orchestrator',
            'details': details
        }
        
        # Append to log file (simplified - in production use proper JSON lines)
        with open(log_file, 'a') as f:
            f.write(str(log_entry) + '\n')
    
    def run(self):
        """Main orchestrator loop"""
        logger.info('Orchestrator started...')
        logger.info(f'Vault: {self.vault}')
        
        while True:
            try:
                files = self.check_needs_action()
                if files:
                    self.process_with_claude(files)
                time.sleep(30)  # Check every 30 seconds
            except KeyboardInterrupt:
                logger.info('Orchestrator stopped by user')
                break
            except Exception as e:
                logger.error(f'Error in orchestrator: {e}')
                time.sleep(30)

if __name__ == '__main__':
    vault = sys.argv[1] if len(sys.argv) > 1 else './AI_Employee_Vault'
    orchestrator = Orchestrator(vault)
    orchestrator.run()
```

### Step 2.6: Test End-to-End Flow

```bash
# Start the file system watcher (Terminal 1)
python watchers/filesystem_watcher.py ./AI_Employee_Vault ./Drop_Folder

# Start the orchestrator (Terminal 2)
python orchestrator.py ./AI_Employee_Vault

# Test: Drop a file in Drop_Folder/
echo "Process this document" > ./Drop_Folder/test_doc.txt

# Verify: Check Needs_Action/ for created .md file
# Verify: Check orchestrator logs
```

---

## Phase 3: Silver Tier - Functional Assistant (20-30 hours)

### Step 3.1: Implement Gmail Watcher

**File:** `watchers/gmail_watcher.py`

```python
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from base_watcher import BaseWatcher
from datetime import datetime
from pathlib import Path
import pickle
import os

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

class GmailWatcher(BaseWatcher):
    def __init__(self, vault_path: str, credentials_path: str, token_path: str = None):
        super().__init__(vault_path, check_interval=120)
        self.credentials_path = Path(credentials_path)
        self.token_path = Path(token_path) if token_path else self.vault_path / 'token.pickle'
        self.processed_ids = set()
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Gmail API"""
        creds = None
        
        if self.token_path.exists():
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)
        
        self.service = build('gmail', 'v1', credentials=creds)
    
    def check_for_updates(self) -> list:
        """Check for new unread important emails"""
        try:
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread is:important',
                maxResults=10
            ).execute()
            
            messages = results.get('messages', [])
            return [m for m in messages if m['id'] not in self.processed_ids]
        except Exception as e:
            self.logger.error(f'Error checking Gmail: {e}')
            return []
    
    def create_action_file(self, message) -> Path:
        """Create action file for email"""
        msg = self.service.users().messages().get(
            userId='me',
            id=message['id'],
            format='full'
        ).execute()
        
        # Extract headers
        headers = {h['name']: h['value'] for h in msg['payload']['headers']}
        
        # Get body
        body = ''
        if 'parts' in msg['payload']:
            for part in msg['payload']['parts']:
                if part['mimeType'] == 'text/plain':
                    import base64
                    body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                    break
        elif 'body' in msg['payload']:
            import base64
            body = base64.urlsafe_b64decode(msg['payload']['body']['data']).decode('utf-8')
        
        content = f'''---
type: email
from: {headers.get('From', 'Unknown')}
to: {headers.get('To', '')}
subject: {headers.get('Subject', 'No Subject')}
received: {datetime.now().isoformat()}
priority: high
status: pending
message_id: {message['id']}
---

# Email: {headers.get('Subject', 'No Subject')}

**From:** {headers.get('From', 'Unknown')}  
**To:** {headers.get('To', '')}  
**Received:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Content

{body[:2000] if body else 'No content'}

## Suggested Actions
- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing
- [ ] Create follow-up task
'''
        
        filepath = self.needs_action / f'EMAIL_{message["id"]}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.md'
        filepath.write_text(content)
        self.processed_ids.add(message['id'])
        return filepath
    
    def run(self):
        """Run the watcher with reconnection logic"""
        self.logger.info(f'Starting {self.__class__.__name__}')
        while True:
            try:
                if not self.service:
                    self._authenticate()
                items = self.check_for_updates()
                for item in items:
                    filepath = self.create_action_file(item)
                    self.logger.info(f'Created action file: {filepath}')
            except Exception as e:
                self.logger.error(f'Error in watcher loop: {e}')
                self.service = None  # Force re-auth on next iteration
            time.sleep(self.check_interval)
```

### Step 3.2: Build Email MCP Server

**File:** `mcp-servers/email-mcp/package.json`

```json
{
  "name": "email-mcp",
  "version": "1.0.0",
  "type": "module",
  "main": "index.js",
  "dependencies": {
    "@modelcontextprotocol/sdk": "^0.5.0",
    "nodemailer": "^6.9.0",
    "googleapis": "^126.0.0"
  }
}
```

**File:** `mcp-servers/email-mcp/index.js`

```javascript
#!/usr/bin/env node
import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from '@modelcontextprotocol/sdk/types.js';
import nodemailer from 'nodemailer';
import { google } from 'googleapis';
import { readFileSync } from 'fs';

const DRY_RUN = process.env.DRY_RUN === 'true';
const vaultPath = process.env.VAULT_PATH || './AI_Employee_Vault';

const server = new Server(
  {
    name: 'email-mcp',
    version: '1.0.0',
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

// Create transporter (configure based on your email provider)
const transporter = nodemailer.createTransport({
  host: process.env.SMTP_HOST || 'smtp.gmail.com',
  port: parseInt(process.env.SMTP_PORT) || 587,
  secure: false,
  auth: {
    user: process.env.SMTP_USER,
    pass: process.env.SMTP_PASS,
  },
});

server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: 'send_email',
        description: 'Send an email to a recipient',
        inputSchema: {
          type: 'object',
          properties: {
            to: { type: 'string', description: 'Recipient email address' },
            subject: { type: 'string', description: 'Email subject' },
            body: { type: 'string', description: 'Email body content' },
            attachment: { type: 'string', description: 'Optional file path to attach' },
          },
          required: ['to', 'subject', 'body'],
        },
      },
      {
        name: 'draft_email',
        description: 'Create a draft email (does not send)',
        inputSchema: {
          type: 'object',
          properties: {
            to: { type: 'string' },
            subject: { type: 'string' },
            body: { type: 'string' },
          },
          required: ['to', 'subject', 'body'],
        },
      },
    ],
  };
});

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;
  
  if (name === 'send_email') {
    const { to, subject, body, attachment } = args;
    
    if (DRY_RUN) {
      console.log(`[DRY RUN] Would send email to ${to}`);
      console.log(`Subject: ${subject}`);
      console.log(`Body: ${body.substring(0, 200)}...`);
      return {
        content: [{ type: 'text', text: `[DRY RUN] Email would be sent to ${to}` }],
      };
    }
    
    const mailOptions = {
      from: process.env.SMTP_USER,
      to,
      subject,
      text: body,
    };
    
    if (attachment) {
      mailOptions.attachments = [{ path: attachment }];
    }
    
    try {
      const info = await transporter.sendMail(mailOptions);
      
      // Log the action
      const logEntry = {
        timestamp: new Date().toISOString(),
        action_type: 'email_send',
        actor: 'email_mcp',
        target: to,
        parameters: { subject },
        result: 'success',
        messageId: info.messageId,
      };
      
      const logPath = `${vaultPath}/Logs/${new Date().toISOString().split('T')[0]}.json`;
      // Append to log file (simplified)
      console.log('Logged:', logEntry);
      
      return {
        content: [{ type: 'text', text: `Email sent successfully. Message ID: ${info.messageId}` }],
      };
    } catch (error) {
      console.error('Error sending email:', error);
      return {
        content: [{ type: 'text', text: `Failed to send email: ${error.message}` }],
        isError: true,
      };
    }
  }
  
  if (name === 'draft_email') {
    const { to, subject, body } = args;
    
    // Save draft to vault
    const draftPath = `${vaultPath}/Drafts/EMAIL_${Date.now()}.md`;
    const content = `---
type: email_draft
to: ${to}
subject: ${subject}
created: ${new Date().toISOString()}
status: draft
---

# Draft Email

**To:** ${to}  
**Subject:** ${subject}

${body}
`;
    
    // Write draft file (in real implementation, use fs.writeFileSync)
    console.log('Draft saved:', draftPath);
    
    return {
      content: [{ type: 'text', text: `Draft saved to ${draftPath}` }],
    };
  }
  
  throw new Error(`Unknown tool: ${name}`);
});

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error('Email MCP server running on stdio');
}

main().catch((error) => {
  console.error('Fatal error:', error);
  process.exit(1);
});
```

### Step 3.3: Configure MCP in Claude Code

**File:** `~/.config/claude-code/mcp.json`

```json
{
  "servers": [
    {
      "name": "email",
      "command": "node",
      "args": ["/absolute/path/to/mcp-servers/email-mcp/index.js"],
      "env": {
        "DRY_RUN": "true",
        "VAULT_PATH": "/absolute/path/to/AI_Employee_Vault",
        "SMTP_HOST": "smtp.gmail.com",
        "SMTP_PORT": "587",
        "SMTP_USER": "your_email@gmail.com",
        "SMTP_PASS": "your_app_password"
      }
    },
    {
      "name": "filesystem",
      "command": "npx",
      "args": ["-y", "@anthropic/filesystem-mcp"],
      "env": {
        "ALLOWED_PATHS": "/absolute/path/to/AI_Employee_Vault"
      }
    }
  ]
}
```

### Step 3.4: Implement Human-in-the-Loop Approval Workflow

**File:** `orchestrator.py` (Add to existing)

```python
# Add these methods to the Orchestrator class

def check_pending_approval(self) -> list:
    """Check for files pending human approval"""
    pending = self.vault / 'Pending_Approval'
    return list(pending.glob('*.md'))

def check_approved(self) -> list:
    """Check for approved files ready for action"""
    approved = self.vault / 'Approved'
    return list(approved.glob('*.md'))

def process_approved_files(self, files: list):
    """Process approved files by triggering MCP actions"""
    for filepath in files:
        content = filepath.read_text()
        
        # Parse frontmatter to get action details
        action_type = self.extract_action_type(content)
        
        logger.info(f'Processing approved {action_type}: {filepath.name}')
        
        if action_type == 'send_email':
            self.trigger_email_mcp(filepath)
        elif action_type == 'payment':
            logger.warning('Payment requires additional MCP server (not implemented in Silver)')
        
        # Move to Done after processing
        dest = self.done / filepath.name
        filepath.rename(dest)
        logger.info(f'Moved to Done: {dest}')
    
    def extract_action_type(self, content: str) -> str:
        """Extract action type from frontmatter"""
        for line in content.split('\n'):
            if line.startswith('action:'):
                return line.split(':')[1].strip()
            if line.startswith('type:'):
                return line.split(':')[1].strip()
        return 'unknown'
    
    def trigger_email_mcp(self, filepath: Path):
        """Trigger email MCP to send approved email"""
        content = filepath.read_text()
        
        # Parse email details from frontmatter
        to = self.extract_field(content, 'to')
        subject = self.extract_field(content, 'subject')
        body = self.extract_field(content, 'body')
        
        if not all([to, subject]):
            logger.error(f'Missing required fields in {filepath.name}')
            return
        
        # In Silver tier, Claude Code handles the actual MCP call
        # This is a placeholder for the workflow
        logger.info(f'Email ready: To={to}, Subject={subject}')
        
        # Log the action
        self.log_action('email_approved', {
            'file': filepath.name,
            'to': to,
            'subject': subject
        })
    
    def extract_field(self, content: str, field: str) -> str:
        """Extract field value from frontmatter"""
        for line in content.split('\n'):
            if line.startswith(f'{field}:'):
                return line.split(':', 1)[1].strip()
        return None
```

### Step 3.5: Set Up Scheduling (Daily Briefing)

**File:** `scheduled_tasks/daily_briefing.py`

```python
#!/usr/bin/env python3
"""
Daily Briefing Generator - Runs at 8 AM to summarize business status
"""

from pathlib import Path
from datetime import datetime, timedelta
import sys

def generate_daily_briefing(vault_path: str):
    vault = Path(vault_path)
    done_folder = vault / 'Done'
    briefings_folder = vault / 'Briefings'
    
    briefings_folder.mkdir(parents=True, exist_ok=True)
    
    today = datetime.now()
    yesterday = today - timedelta(days=1)
    
    # Find completed tasks from yesterday
    completed_tasks = []
    if done_folder.exists():
        for f in done_folder.glob(f'*{yesterday.strftime("%Y%m%d")}*.md'):
            completed_tasks.append(f.name)
    
    # Generate briefing
    briefing_content = f'''---
generated: {today.isoformat()}
period: {yesterday.strftime('%Y-%m-%d')}
---

# Daily Briefing - {today.strftime('%Y-%m-%d')}

## Summary
Generated automatically at {today.strftime('%H:%M')}

## Completed Tasks (Yesterday)
{chr(10).join(['- [x] ' + t for t in completed_tasks]) if completed_tasks else '- No tasks completed'}

## Pending Items
Check /Needs_Action folder for items requiring attention.

## Today's Focus
- [ ] Review pending items
- [ ] Process any approvals needed
- [ ] Update Dashboard.md

---
*Generated by AI Employee Daily Briefing*
'''
    
    briefing_file = briefings_folder / f'{today.strftime("%Y-%m-%d")}_Daily_Briefing.md'
    briefing_file.write_text(briefing_content)
    
    print(f'Briefing generated: {briefing_file}')
    return briefing_file

if __name__ == '__main__':
    vault = sys.argv[1] if len(sys.argv) > 1 else './AI_Employee_Vault'
    generate_daily_briefing(vault)
```

**Add to crontab (Mac/Linux):**

```bash
# Edit crontab
crontab -e

# Add line for daily briefing at 8 AM
0 8 * * * cd /path/to/AI_Employee_Vault && python scheduled_tasks/daily_briefing.py
```

### Step 3.6: Implement Ralph Wiggum Loop

**File:** `ralph_loop.py`

```python
#!/usr/bin/env python3
"""
Ralph Wiggum Loop - Keeps Claude working until task is complete

Reference: https://github.com/anthropics/claude-code/tree/main/.claude/plugins/ralph-wiggum
"""

import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime

class RalphLoop:
    def __init__(self, vault_path: str, max_iterations: int = 10):
        self.vault = Path(vault_path)
        self.max_iterations = max_iterations
        self.done_folder = self.vault / 'Done'
    
    def is_task_complete(self, completion_check: str) -> bool:
        """Check if task is complete based on completion criteria"""
        if completion_check.startswith('file:'):
            # Check if specific file exists in Done
            filename = completion_check.replace('file:', '')
            return (self.done_folder / filename).exists()
        elif completion_check == 'folder_empty':
            # Check if Needs_Action is empty
            needs_action = self.vault / 'Needs_Action'
            return len(list(needs_action.glob('*.md'))) == 0
        return False
    
    def run(self, prompt: str, completion_check: str = 'folder_empty'):
        """Run Claude in a loop until completion"""
        iteration = 0
        
        while iteration < self.max_iterations:
            iteration += 1
            print(f'\n=== Ralph Loop Iteration {iteration}/{self.max_iterations} ===')
            
            # Run Claude with the prompt
            claude_cmd = ['claude', '--prompt', prompt]
            
            try:
                result = subprocess.run(
                    claude_cmd,
                    cwd=str(self.vault),
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minute timeout per iteration
                )
                
                print(result.stdout)
                if result.stderr:
                    print(result.stderr, file=sys.stderr)
                
                # Check completion
                if self.is_task_complete(completion_check):
                    print('\n✓ Task complete!')
                    break
                
                # Check for completion promise in output
                if '<promise>TASK_COMPLETE</promise>' in result.stdout:
                    print('\n✓ Claude signaled completion!')
                    break
                
                # Re-inject prompt for next iteration
                prompt = f'Continue working. Previous output:\n{result.stdout[-2000:]}\n\nComplete the task.'
                
            except subprocess.TimeoutExpired:
                print(f'Iteration {iteration} timed out')
            except Exception as e:
                print(f'Error in iteration {iteration}: {e}')
                break
        
        if iteration >= self.max_iterations:
            print(f'\n⚠ Max iterations ({self.max_iterations}) reached')

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: python ralph_loop.py "<prompt>" [completion_check]')
        sys.exit(1)
    
    vault = './AI_Employee_Vault'
    prompt = sys.argv[1]
    completion = sys.argv[2] if len(sys.argv) > 2 else 'folder_empty'
    
    loop = RalphLoop(vault)
    loop.run(prompt, completion)
```

---

## Phase 4: Gold Tier - Autonomous Employee (40+ hours)

### Step 4.1: Deploy Odoo Community Edition

**Option A: Local Docker Deployment**

```yaml
# docker-compose.yml
version: '3.8'
services:
  odoo:
    image: odoo:19.0
    container_name: odoo_community
    ports:
      - "8069:8069"
    volumes:
      - odoo-web-data:/var/lib/odoo
      - ./odoo-config:/etc/odoo
      - ./odoo-addons:/mnt/extra-addons
    environment:
      - HOST=db
      - USER=odoo
      - PASSWORD=odoo
    depends_on:
      - db
  
  db:
    image: postgres:15
    container_name: odoo_db
    environment:
      - POSTGRES_DB=postgres
      - POSTGRES_USER=odoo
      - POSTGRES_PASSWORD=odoo
    volumes:
      - odoo-db-data:/var/lib/postgresql/data

volumes:
  odoo-web-data:
  odoo-db-data:
```

```bash
# Start Odoo
docker-compose up -d

# Access at http://localhost:8069
# Create database and install Accounting module
```

**Option B: Cloud VM Deployment (for Platinum)**

```bash
# On Oracle Cloud Free VM or AWS EC2
sudo apt update
sudo apt install docker.io docker-compose -y

# Clone and configure
git clone <your-repo>
cd AI_Employee_Vault
docker-compose up -d

# Set up HTTPS with Let's Encrypt
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d your-domain.com
```

### Step 4.2: Build Odoo MCP Server

**File:** `mcp-servers/odoo-mcp/odoo_client.py`

```python
import requests
import json
from typing import Optional, List, Dict

class OdooClient:
    def __init__(self, base_url: str, api_key: str, database: str):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.database = database
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'bearer {api_key}',
            'X-Odoo-Database': database,
            'Content-Type': 'application/json'
        })
    
    def _post(self, model: str, method: str, data: dict = None) -> dict:
        """Make POST request to Odoo JSON-RPC API"""
        url = f'{self.base_url}/json/2/{model}/{method}'
        response = self.session.post(url, json=data or {})
        response.raise_for_status()
        return response.json()
    
    # Accounting Methods
    
    def search_invoices(self, domain: List = None, fields: List = None) -> List[dict]:
        """Search for invoices"""
        data = {
            'context': {'lang': 'en_US'},
            'domain': domain or [],
            'fields': fields or ['name', 'partner_id', 'amount_total', 'state', 'invoice_date']
        }
        return self._post('account.move', 'search_read', data)
    
    def create_invoice(self, partner_id: int, invoice_lines: List[dict], 
                       move_type: str = 'out_invoice') -> int:
        """Create a new invoice"""
        data = {
            'context': {'lang': 'en_US'},
            'values': {
                'move_type': move_type,
                'partner_id': partner_id,
                'invoice_line_ids': [
                    (0, 0, line) for line in invoice_lines
                ]
            }
        }
        return self._post('account.move', 'create', data)
    
    def post_invoice(self, invoice_id: int) -> bool:
        """Post/confirm an invoice"""
        data = {
            'ids': [invoice_id],
            'context': {'lang': 'en_US'}
        }
        result = self._post('account.move', 'action_post', data)
        return True
    
    def read_invoice(self, invoice_id: int, fields: List = None) -> dict:
        """Read invoice details"""
        data = {
            'ids': [invoice_id],
            'context': {'lang': 'en_US'},
            'fields': fields or ['name', 'partner_id', 'amount_total', 'state', 
                                'invoice_date', 'invoice_line_ids']
        }
        results = self._post('account.move', 'read', data)
        return results[0] if results else None
    
    def search_partner(self, domain: List = None) -> List[dict]:
        """Search for contacts/partners"""
        data = {
            'context': {'lang': 'en_US'},
            'domain': domain or [],
            'fields': ['name', 'email', 'phone']
        }
        return self._post('res.partner', 'search_read', data)
    
    def create_payment(self, partner_id: int, amount: float, 
                       payment_type: str = 'inbound') -> int:
        """Create a payment record"""
        data = {
            'context': {'lang': 'en_US'},
            'values': {
                'partner_id': partner_id,
                'amount': amount,
                'payment_type': payment_type,
                'payment_method_line_id': 1  # Default payment method
            }
        }
        return self._post('account.payment', 'create', data)
```

**File:** `mcp-servers/odoo-mcp/index.js`

```javascript
#!/usr/bin/env node
import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from '@modelcontextprotocol/sdk/types.js';
import { OdooClient } from './odoo_client.js';

const DRY_RUN = process.env.DRY_RUN === 'true';
const vaultPath = process.env.VAULT_PATH || './AI_Employee_Vault';

const server = new Server(
  {
    name: 'odoo-mcp',
    version: '1.0.0',
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

// Initialize Odoo client
const odoo = new OdooClient(
  process.env.ODOO_URL || 'http://localhost:8069',
  process.env.ODOO_API_KEY,
  process.env.ODOO_DATABASE
);

server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: 'list_invoices',
        description: 'List invoices from Odoo accounting',
        inputSchema: {
          type: 'object',
          properties: {
            state: { type: 'string', enum: ['draft', 'posted', 'cancel'] },
            move_type: { type: 'string', enum: ['out_invoice', 'in_invoice'] },
          },
        },
      },
      {
        name: 'create_invoice',
        description: 'Create a new invoice in Odoo',
        inputSchema: {
          type: 'object',
          properties: {
            partner_id: { type: 'integer' },
            lines: { 
              type: 'array', 
              items: {
                type: 'object',
                properties: {
                  product_id: { type: 'integer' },
                  quantity: { type: 'number' },
                  price_unit: { type: 'number' },
                  name: { type: 'string' }
                }
              }
            },
          },
          required: ['partner_id', 'lines'],
        },
      },
      {
        name: 'post_invoice',
        description: 'Post/confirm an invoice (makes it official)',
        inputSchema: {
          type: 'object',
          properties: {
            invoice_id: { type: 'integer' },
          },
          required: ['invoice_id'],
        },
      },
      {
        name: 'get_invoice',
        description: 'Get details of a specific invoice',
        inputSchema: {
          type: 'object',
          properties: {
            invoice_id: { type: 'integer' },
          },
          required: ['invoice_id'],
        },
      },
      {
        name: 'search_partner',
        description: 'Search for contacts/customers',
        inputSchema: {
          type: 'object',
          properties: {
            name: { type: 'string' },
            email: { type: 'string' },
          },
        },
      },
    ],
  };
});

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;
  
  try {
    if (name === 'list_invoices') {
      const domain = [];
      if (args.state) domain.push(['state', '=', args.state]);
      if (args.move_type) domain.push(['move_type', '=', args.move_type]);
      
      const invoices = await odoo.search_invoices(domain);
      return {
        content: [{ 
          type: 'text', 
          text: JSON.stringify(invoices, null, 2) 
        }],
      };
    }
    
    if (name === 'create_invoice') {
      if (DRY_RUN) {
        return {
          content: [{ 
            type: 'text', 
            text: `[DRY RUN] Would create invoice for partner ${args.partner_id}` 
          }],
        };
      }
      
      const invoice_id = await odoo.create_invoice(args.partner_id, args.lines);
      return {
        content: [{ 
          type: 'text', 
          text: `Invoice created with ID: ${invoice_id}` 
        }],
      };
    }
    
    if (name === 'post_invoice') {
      if (DRY_RUN) {
        return {
          content: [{ 
            type: 'text', 
            text: `[DRY RUN] Would post invoice ${args.invoice_id}` 
          }],
        };
      }
      
      await odoo.post_invoice(args.invoice_id);
      return {
        content: [{ 
          type: 'text', 
          text: `Invoice ${args.invoice_id} posted successfully` 
        }],
      };
    }
    
    if (name === 'get_invoice') {
      const invoice = await odoo.read_invoice(args.invoice_id);
      return {
        content: [{ 
          type: 'text', 
          text: JSON.stringify(invoice, null, 2) 
        }],
      };
    }
    
    if (name === 'search_partner') {
      const domain = [];
      if (args.name) domain.push(['name', 'ilike', args.name]);
      if (args.email) domain.push(['email', '=', args.email]);
      
      const partners = await odoo.search_partner(domain);
      return {
        content: [{ 
          type: 'text', 
          text: JSON.stringify(partners, null, 2) 
        }],
      };
    }
    
    throw new Error(`Unknown tool: ${name}`);
  } catch (error) {
    console.error('Odoo MCP error:', error);
    return {
      content: [{ type: 'text', text: `Error: ${error.message}` }],
      isError: true,
    };
  }
});

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error('Odoo MCP server running on stdio');
}

main().catch((error) => {
  console.error('Fatal error:', error);
  process.exit(1);
});
```

### Step 4.3: Implement CEO Briefing Generator

**File:** `scheduled_tasks/ceo_briefing.py`

```python
#!/usr/bin/env python3
"""
Monday Morning CEO Briefing Generator
Runs every Sunday night to prepare weekly business summary
"""

from pathlib import Path
from datetime import datetime, timedelta
import json
import re
import sys

class CEOBriefingGenerator:
    def __init__(self, vault_path: str):
        self.vault = Path(vault_path)
        self.done_folder = self.vault / 'Done'
        self.briefings_folder = self.vault / 'Briefings'
        self.accounting_folder = self.vault / 'Accounting'
        self.goals_file = self.vault / 'Business_Goals.md'
        
        self.briefings_folder.mkdir(parents=True, exist_ok=True)
    
    def get_week_date_range(self) -> tuple:
        """Get last week's date range (Monday to Sunday)"""
        today = datetime.now()
        # Last Monday
        last_monday = today - timedelta(days=today.weekday(), weeks=1)
        # Last Sunday
        last_sunday = last_monday + timedelta(days=6)
        return last_monday, last_sunday
    
    def parse_business_goals(self) -> dict:
        """Parse Business_Goals.md for targets"""
        if not self.goals_file.exists():
            return {}
        
        content = self.goals_file.read_text()
        
        # Extract revenue target
        revenue_match = re.search(r'Monthly goal: \$?([\d,]+)', content)
        monthly_goal = float(revenue_match.group(1).replace(',', '')) if revenue_match else 10000
        
        # Extract MTD
        mtd_match = re.search(r'Current MTD: \$?([\d,]+)', content)
        mtd = float(mtd_match.group(1).replace(',', '')) if mtd_match else 0
        
        return {
            'monthly_goal': monthly_goal,
            'mtd': mtd
        }
    
    def analyze_completed_tasks(self, start_date: datetime, end_date: datetime) -> list:
        """Analyze completed tasks in date range"""
        completed = []
        
        if not self.done_folder.exists():
            return completed
        
        for f in self.done_folder.glob('*.md'):
            content = f.read_text()
            
            # Try to extract date from filename or content
            # Simplified: check if file was modified in date range
            mtime = datetime.fromtimestamp(f.stat().st_mtime)
            if start_date <= mtime <= end_date:
                completed.append({
                    'file': f.name,
                    'date': mtime.strftime('%Y-%m-%d'),
                    'content': content[:200]  # First 200 chars
                })
        
        return completed
    
    def analyze_transactions(self, start_date: datetime, end_date: datetime) -> dict:
        """Analyze bank transactions for revenue"""
        transactions = {
            'total_revenue': 0,
            'total_expenses': 0,
            'subscriptions': [],
            'transactions': []
        }
        
        # Look for accounting files
        current_month = self.accounting_folder / f'{datetime.now().strftime("%Y-%m")}_Transactions.md'
        
        if current_month.exists():
            content = current_month.read_text()
            # Parse transactions (simplified - adapt to your format)
            # In production, integrate with Odoo or bank API
        
        return transactions
    
    def identify_bottlenecks(self, tasks: list) -> list:
        """Identify tasks that took too long"""
        bottlenecks = []
        
        # Analyze time between creation and completion
        # This requires tracking in file metadata
        # Simplified version for now
        
        return bottlenecks
    
    def generate_subscription_audit(self, transactions: dict) -> list:
        """Audit subscriptions for cost optimization"""
        suggestions = []
        
        # Common subscription patterns
        SUBSCRIPTION_PATTERNS = {
            'netflix.com': 'Netflix',
            'spotify.com': 'Spotify',
            'adobe.com': 'Adobe Creative Cloud',
            'notion.so': 'Notion',
            'slack.com': 'Slack',
            'github.com': 'GitHub',
            'vercel.com': 'Vercel',
        }
        
        # Check for subscriptions with no recent activity
        # This would integrate with actual usage data in production
        
        return suggestions
    
    def generate_briefing(self) -> Path:
        """Generate the CEO Briefing document"""
        today = datetime.now()
        last_monday, last_sunday = self.get_week_date_range()
        
        # Gather data
        goals = self.parse_business_goals()
        completed_tasks = self.analyze_completed_tasks(last_monday, last_sunday)
        transactions = self.analyze_transactions(last_monday, last_sunday)
        bottlenecks = self.identify_bottlenecks(completed_tasks)
        subscription_suggestions = self.generate_subscription_audit(transactions)
        
        # Calculate metrics
        weekly_revenue = transactions['total_revenue']
        mtd = goals.get('mtd', 0)
        monthly_goal = goals.get('monthly_goal', 10000)
        mtd_percentage = (mtd / monthly_goal * 100) if monthly_goal > 0 else 0
        
        # Determine trend
        if mtd_percentage >= 45:  # Assuming we're mid-month
            trend = "On track"
        elif mtd_percentage >= 30:
            trend = "Behind - needs attention"
        else:
            trend = "Significantly behind - action required"
        
        # Generate briefing content
        briefing_content = f'''---
generated: {today.isoformat()}
period: {last_monday.strftime('%Y-%m-%d')} to {last_sunday.strftime('%Y-%m-%d')}
---

# Monday Morning CEO Briefing

## Executive Summary
{self._generate_executive_summary(weekly_revenue, mtd_percentage, len(completed_tasks), len(bottlenecks))}

## Revenue
- **This Week**: ${weekly_revenue:,.2f}
- **MTD**: ${mtd:,.2f} ({mtd_percentage:.1f}% of ${monthly_goal:,.2f} target)
- **Trend**: {trend}

## Completed Tasks
{self._format_completed_tasks(completed_tasks)}

## Bottlenecks
{self._format_bottlenecks(bottlenecks)}

## Proactive Suggestions

### Cost Optimization
{self._format_subscription_suggestions(subscription_suggestions)}

### Upcoming Deadlines
- [Add based on project dates from Business_Goals.md]

---
*Generated by AI Employee v0.1 - Gold Tier*
'''
        
        # Write briefing file
        briefing_file = self.briefings_folder / f'{today.strftime("%Y-%m-%d")}_Monday_Briefing.md'
        briefing_file.write_text(briefing_content)
        
        print(f'CEO Briefing generated: {briefing_file}')
        return briefing_file
    
    def _generate_executive_summary(self, revenue: float, mtd_pct: float, 
                                    tasks_completed: int, bottlenecks: int) -> str:
        """Generate executive summary text"""
        if revenue > 0 and tasks_completed > 0 and bottlenecks == 0:
            return "Strong week with revenue generation and task completion. No bottlenecks identified."
        elif bottlenecks > 0:
            return f"Productive week with {tasks_completed} tasks completed. {bottlenecks} bottleneck(s) identified for review."
        elif revenue == 0:
            return "Quiet week with no revenue recorded. Review pipeline and follow up on pending items."
        else:
            return "Mixed week - review completed tasks and address pending items."
    
    def _format_completed_tasks(self, tasks: list) -> str:
        """Format completed tasks section"""
        if not tasks:
            return '- No tasks completed this week'
        
        lines = []
        for task in tasks[:10]:  # Limit to 10
            lines.append(f"- [x] {task['file']} ({task['date']})")
        
        if len(tasks) > 10:
            lines.append(f'- ... and {len(tasks) - 10} more')
        
        return '\n'.join(lines)
    
    def _format_bottlenecks(self, bottlenecks: list) -> str:
        """Format bottlenecks section"""
        if not bottlenecks:
            return '- No bottlenecks identified'
        
        lines = []
        for bn in bottlenecks:
            lines.append(f"| {bn.get('task', 'Unknown')} | {bn.get('expected', 'N/A')} | {bn.get('actual', 'N/A')} | {bn.get('delay', 'N/A')} |")
        
        return '| Task | Expected | Actual | Delay |\n|------|----------|--------|-------|\n' + '\n'.join(lines)
    
    def _format_subscription_suggestions(self, suggestions: list) -> str:
        """Format subscription audit suggestions"""
        if not suggestions:
            return '- No subscription optimizations identified'
        
        lines = []
        for sug in suggestions:
            lines.append(f"- **{sug.get('name')}**: {sug.get('reason')}. Cost: ${sug.get('cost', 0):.2f}/month")
            lines.append(f"  - [ACTION] Review subscription Move to /Pending_Approval")
        
        return '\n'.join(lines)

if __name__ == '__main__':
    vault = sys.argv[1] if len(sys.argv) > 1 else './AI_Employee_Vault'
    generator = CEOBriefingGenerator(vault)
    generator.generate_briefing()
```

**Add to crontab for Sunday 10 PM:**

```bash
# Sunday at 10 PM - Generate CEO Briefing
0 22 * * 0 cd /path/to/AI_Employee_Vault && python scheduled_tasks/ceo_briefing.py
```

### Step 4.4: Social Media Integration

**File:** `mcp-servers/social-mcp/index.js`

```javascript
#!/usr/bin/env node
import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from '@modelcontextprotocol/sdk/types.js';

const DRY_RUN = process.env.DRY_RUN === 'true';
const vaultPath = process.env.VAULT_PATH || './AI_Employee_Vault';

const server = new Server(
  {
    name: 'social-mcp',
    version: '1.0.0',
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: 'schedule_linkedin_post',
        description: 'Schedule a LinkedIn post (requires approval before posting)',
        inputSchema: {
          type: 'object',
          properties: {
            content: { type: 'string', description: 'Post content' },
            scheduled_time: { type: 'string', description: 'ISO 8601 datetime' },
          },
          required: ['content'],
        },
      },
      {
        name: 'post_to_twitter',
        description: 'Post to Twitter/X',
        inputSchema: {
          type: 'object',
          properties: {
            content: { type: 'string', description: 'Tweet content (max 280 chars)' },
          },
          required: ['content'],
        },
      },
      {
        name: 'get_social_summary',
        description: 'Get summary of social media activity',
        inputSchema: {
          type: 'object',
          properties: {
            platform: { type: 'string', enum: ['linkedin', 'twitter', 'all'] },
            days: { type: 'integer', description: 'Number of days to summarize' },
          },
        },
      },
    ],
  };
});

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;
  
  try {
    if (name === 'schedule_linkedin_post') {
      if (DRY_RUN) {
        return {
          content: [{ 
            type: 'text', 
            text: `[DRY RUN] Would schedule LinkedIn post:\n${args.content.substring(0, 100)}...` 
          }],
        };
      }
      
      // Create approval file instead of posting directly
      const approvalFile = `${vaultPath}/Pending_Approval/LINKEDIN_POST_${Date.now()}.md`;
      const content = `---
type: social_post_approval
platform: linkedin
content: |
${args.content.split('\n').map(l => '  ' + l).join('\n')}
scheduled_time: ${args.scheduled_time || 'ASAP'}
created: ${new Date().toISOString()}
status: pending
---

# LinkedIn Post Approval

## Content
${args.content}

## Scheduled Time
${args.scheduled_time || 'ASAP'}

## To Approve
Move this file to /Approved folder.

## To Reject
Move this file to /Rejected folder.
`;
      
      // In real implementation, write file
      console.log('Approval file created:', approvalFile);
      
      return {
        content: [{ 
          type: 'text', 
          text: `Post approval request created. Move file from /Pending_Approval to /Approved to post.` 
        }],
      };
    }
    
    if (name === 'post_to_twitter') {
      if (DRY_RUN) {
        return {
          content: [{ 
            type: 'text', 
            text: `[DRY RUN] Would post to Twitter: ${args.content.substring(0, 100)}...` 
          }],
        };
      }
      
      // Twitter API integration here
      // Requires Twitter API v2 credentials
      
      return {
        content: [{ 
          type: 'text', 
          text: `Posted to Twitter successfully` 
        }],
      };
    }
    
    if (name === 'get_social_summary') {
      // Generate summary from vault logs
      const summary = {
        linkedin: { posts: 0, engagement: 0 },
        twitter: { posts: 0, engagement: 0 },
      };
      
      return {
        content: [{ 
          type: 'text', 
          text: JSON.stringify(summary, null, 2) 
        }],
      };
    }
    
    throw new Error(`Unknown tool: ${name}`);
  } catch (error) {
    console.error('Social MCP error:', error);
    return {
      content: [{ type: 'text', text: `Error: ${error.message}` }],
      isError: true,
    };
  }
});

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error('Social MCP server running on stdio');
}

main().catch((error) => {
  console.error('Fatal error:', error);
  process.exit(1);
});
```

---

## Phase 5: Platinum Tier - Production Deployment (60+ hours)

### Step 5.1: Cloud VM Setup

**Oracle Cloud Free VM Setup:**

```bash
# SSH into VM
ssh -i ~/.ssh/oci_key opc@<vm-public-ip>

# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
sudo apt install docker.io docker-compose -y
sudo usermod -aG docker $USER

# Install Node.js
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs

# Install Python
sudo apt install python3.13 python3.13-venv python3-pip -y

# Clone your repository
git clone <your-repo-url>
cd AI_Employee_Vault

# Set up environment
cp .env.example .env
# Edit .env with production values

# Install dependencies
npm install
pip3 install -r requirements.txt

# Start services with PM2
pm2 start orchestrator.py --interpreter python3
pm2 start watchers/gmail_watcher.py --interpreter python3
pm2 start watchers/filesystem_watcher.py --interpreter python3
pm2 save

# Configure PM2 startup
pm2 startup
# Run the generated command
```

### Step 5.2: Git-Based Vault Sync

**File:** `.gitignore`

```gitignore
# NEVER sync secrets
.env
*.pem
*.key
token.pickle
credentials.json

# Session files
whatsapp_session/
browser_sessions/

# Logs (keep structure, not content)
Logs/*.json
!Logs/.gitkeep

# Temporary files
*.tmp
*.bak
__pycache__/
node_modules/

# In_Progress claims (agent-specific)
In_Progress/*/
```

**File:** `sync/sync_vault.sh`

```bash
#!/bin/bash
# Vault Sync Script - Run before and after agent operations

VAULT_PATH="${VAULT_PATH:-./AI_Employee_Vault}"
REMOTE_NAME="${REMOTE_NAME:-origin}"
BRANCH="${BRANCH:-main}"

cd "$VAULT_PATH"

echo "=== Vault Sync ==="
echo "Time: $(date)"

# Pull latest changes
echo "Pulling latest changes..."
git pull $REMOTE_NAME $BRANCH --rebase

# Check for conflicts in claim files
echo "Checking for work claims..."

# Push local changes
echo "Pushing local changes..."
git add -A
git commit -m "Sync: $(date '+%Y-%m-%d %H:%M:%S')" || echo "No changes to commit"
git push $REMOTE_NAME $BRANCH

echo "Sync complete"
```

### Step 5.3: Cloud/Local Split Architecture

**Cloud Agent Responsibilities:**
- Email triage and draft replies
- Social post drafts and scheduling
- Initial document processing
- Data aggregation

**Local Agent Responsibilities:**
- Human-in-the-loop approvals
- WhatsApp session (requires local browser)
- Payment/banking actions
- Final send/post decisions

**File:** `cloud_local_protocol.md`

```markdown
# Cloud/Local Agent Protocol

## File-Based Communication

### Cloud → Local
Cloud writes to:
- `/Updates/Cloud_<timestamp>.md` - Status updates
- `/Pending_Approval/<item>.md` - Items needing approval
- `/Drafts/<type>_<timestamp>.md` - Draft content

### Local → Cloud
Local writes to:
- `/Updates/Local_<timestamp>.md` - Approval decisions
- `/Signals/<signal>.md` - Control signals

## Claim-by-Move Rule

1. Agent wanting to work moves file from `/Needs_Action/` to `/In_Progress/<agent_id>/`
2. Other agents must ignore files in `/In_Progress/` folders
3. When complete, move to `/Done/`

## Single-Writer Rule

- Only Local can write to `Dashboard.md`
- Cloud writes updates to `/Updates/`
- Local merges updates into Dashboard

## Security Boundaries

| Resource | Cloud Access | Local Access |
|----------|-------------|--------------|
| Gmail API | Read + Draft | Send |
| WhatsApp | None | Full |
| Banking | Read-only | Write (with approval) |
| Social Media | Draft | Post |
| Odoo | Read + Draft | Post |
```

---

## Testing Checklist

### Bronze Tier Testing
- [ ] File System Watcher creates files in `/Needs_Action`
- [ ] Claude Code can read vault files
- [ ] Claude Code can write to vault
- [ ] Orchestrator detects new files
- [ ] Files move to `/Done` after processing

### Silver Tier Testing
- [ ] Gmail Watcher detects new emails
- [ ] Email MCP sends emails (in DRY_RUN mode first)
- [ ] Approval workflow creates files in `/Pending_Approval`
- [ ] Moving file to `/Approved` triggers action
- [ ] Daily briefing generates at scheduled time
- [ ] Ralph Wiggum loop keeps Claude working

### Gold Tier Testing
- [ ] Odoo MCP connects to Odoo instance
- [ ] Can create invoice in Odoo
- [ ] Can post invoice (with approval)
- [ ] CEO Briefing generates weekly
- [ ] Social media posts scheduled
- [ ] Error recovery works (simulate API failure)

### Platinum Tier Testing
- [ ] Cloud VM runs 24/7
- [ ] Git sync works without conflicts
- [ ] Cloud/Local handoff works (email arrives while Local offline)
- [ ] Secrets never sync to cloud
- [ ] Health monitoring alerts on failures

---

## Security Checklist

- [ ] `.env` file in `.gitignore`
- [ ] API keys stored in environment variables
- [ ] DRY_RUN enabled during development
- [ ] Rate limiting implemented for all external APIs
- [ ] Audit logging enabled
- [ ] HITL required for payments and sensitive actions
- [ ] Credentials rotated monthly
- [ ] HTTPS enabled for cloud deployment
- [ ] Firewall rules configured on cloud VM
- [ ] Regular backups configured

---

## Submission Checklist

- [ ] GitHub repository created (public or with judge access)
- [ ] README.md with:
  - Architecture overview
  - Setup instructions
  - Tier declaration
  - Security disclosure
- [ ] Demo video (5-10 minutes) showing:
  - Watcher detecting new item
  - Claude processing and creating plan
  - HITL approval workflow
  - MCP action execution
  - CEO Briefing output
- [ ] Submit form completed: https://forms.gle/JR9T1SJq5rmQyGkGA

---

## Timeline Summary

| Week | Focus | Deliverables |
|------|-------|--------------|
| 1 | Setup | Environment ready, core documents created |
| 2 | Bronze | File watcher + Claude integration working |
| 3 | Silver | Gmail watcher + Email MCP + HITL |
| 4 | Silver | Scheduling + Ralph Wiggum loop |
| 5 | Gold | Odoo deployment + MCP server |
| 6 | Gold | CEO Briefing + Social media |
| 7 | Gold | Error handling + audit logging |
| 8 | Platinum | Cloud VM deployment |
| 9 | Platinum | Cloud/Local sync architecture |
| 10 | Polish | Demo video + documentation + submission |

---

## Key Resources

- **Wednesday Meetings**: Every Wednesday 10:00 PM PKT
  - Zoom: https://us06web.zoom.us/j/87188707642?pwd=a9XloCsinvn1JzICbPc2YGUvWTbOTr.1
  - YouTube: https://www.youtube.com/@panaversity

- **Documentation**:
  - Claude Code: https://agentfactory.panaversity.org/docs/AI-Tool-Landscape/claude-code-features-and-workflows
  - Odoo API: https://www.odoo.com/documentation/19.0/developer/reference/external_api.html
  - MCP: https://modelcontextprotocol.io/introduction
  - Agent Skills: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview

- **Reference Implementations**:
  - Ralph Wiggum: https://github.com/anthropics/claude-code/tree/main/.claude/plugins/ralph-wiggum
  - MCP Servers: https://github.com/anthropics/mcp-servers

---

## Notes

- Start with Bronze tier and iterate
- Always test in DRY_RUN mode first
- Attend Wednesday meetings for support
- Document lessons learned for submission
- Security is non-negotiable - implement HITL for sensitive actions
- The goal is a working prototype, not perfection

**Good luck with your Digital FTE hackathon!**
