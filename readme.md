# Email Tool CLI
by Felipe Carvajal Brown

Email scraper and verifier with two separate functions:
1. **Parse** - Scrape email addresses from webpages
2. **Verify** - Verify if email addresses exist via SMTP

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start (For Non-Technical Users)

**Windows:** Double-click `run.bat`

**Linux/Mac:** Double-click `run.sh` or run `./run.sh` in terminal

This launches the interactive menu automatically.

---

## Usage

The tool provides three modes of operation:

### Interactive Mode (Recommended)

Launch an interactive menu interface:

```bash
python main.py interactive
```

**Features:**
- Visual menu with copyleft logo
- Select parse or verify without retyping commands
- Save scraped emails to file
- Clean, user-friendly interface
- Press Enter to continue between operations

---

### 1. Parse (Scrape Emails from Webpage)

Extract all email addresses found on a webpage:

```bash
python main.py parse <URL>
```

**Options:**
- `--timeout INT` - Request timeout in seconds (default: 30)
- `--delay FLOAT` - Delay before request in seconds (default: 2.0, helps avoid rate limiting)

**Example:**
```bash
# Basic scraping with default 2s delay
python main.py parse https://example.com/contact

# Custom delay to avoid aggressive rate limiting
python main.py parse --delay 5.0 https://example.com/contact
```

**What it does:**
- Fetches the webpage content with anti-bot headers
- **Adds configurable delay (default 2 seconds) to avoid rate limiting**
- Extracts emails from multiple sources:
  - Visible text content
  - HTML attributes (href, data-*, etc.)
  - **Inline CSS and style tags**
  - **JavaScript/script tags**
  - **HTML comments**
  - **Obfuscated patterns** (user[at]domain[dot]com, &#64; entities)
- Filters out common false positives (images, placeholder emails)
- Displays unique emails found

---

### 2. Parse File (Scrape Emails from Documents)

Extract email addresses from local files:

```bash
python main.py parsefile <FILEPATH>
```

**Supported formats:**
- PDF (.pdf)
- Word Documents (.docx)
- Text Files (.txt)
- HTML Files (.html, .htm)

**Example:**
```bash
python main.py parsefile document.pdf
python main.py parsefile contacts.docx
python main.py parsefile data.txt
```

**What it does:**
- Reads local file content
- Extracts emails from:
  - PDF: All pages and text layers
  - DOCX: Paragraphs, tables, headers, footers
  - TXT: Plain text content
  - HTML: Same deep parsing as web scraping
- Detects obfuscated patterns in all formats
- No network delay needed (local processing)

---

### 3. Verify Email

Verify if an email address exists by connecting to mail server:

```bash
python main.py verify <EMAIL>
```

**Options:**
- `--timeout INT` - SMTP connection timeout in seconds (default: 10)
- `--from-email TEXT` - Email to use in MAIL FROM command (default: verify@example.com)

**Example:**
```bash
python main.py verify user@example.com
```

**What it does:**
- Validates email format
- Looks up MX (mail exchange) records for the domain
- Attempts SMTP connection to mail server
- Sends RCPT TO command to check if mailbox exists
- Reports if email is valid, invalid, or unknown

**Note:** Some mail servers block verification attempts for privacy/security, which may result in "unknown" status even for valid emails.

---

## Architecture

```
email-verifier/
├── src/
│   ├── scraper/              # Web scraping
│   │   ├── __init__.py
│   │   └── email_scraper.py
│   ├── verifier/             # SMTP verification
│   │   ├── __init__.py
│   │   └── email_verifier.py
│   ├── cli/                  # CLI interfaces
│   │   ├── __init__.py
│   │   ├── commands.py       # Direct CLI commands
│   │   └── interactive.py    # Interactive menu
│   └── __init__.py
├── main.py                   # Entry point
└── requirements.txt
```

## How It Works

### Parse Command
1. Fetches webpage HTML
2. Uses regex pattern to find email addresses
3. Filters out invalid patterns and common false positives
4. Returns deduplicated list

### Verify Command
1. **Format Validation**: Checks basic email syntax
2. **DNS Lookup**: Queries MX records for the domain
3. **SMTP Connection**: Connects to mail server
4. **Mailbox Check**: Sends RCPT TO command
5. **Result Interpretation**:
   - `250` response → Email exists (VALID)
   - `5xx` response → Email doesn't exist (INVALID)
   - Connection issues → Cannot verify (UNKNOWN)

## Limitations

**Parse:**
- Cannot scrape JavaScript-rendered content (SPA frameworks like React, Vue)
- Respects robots.txt is NOT implemented (be ethical!)
- Rate limiting still possible on aggressive scraping despite delays
- Some sites may require longer delays or block scraping entirely

**Verify:**
- Some mail servers reject verification attempts (Gmail, Outlook, Yahoo)
- Spamhaus and other blocklists commonly block verification IPs
- Catch-all domains always return "valid"
- Greylisting can cause false "unknown" results
- Rate limiting may block repeated checks

**Common Spamhaus Block:**
Many major email providers use Spamhaus to block SMTP verification attempts. If you see "Blocked by spam filter", it means:
- Your IP is on a blocklist OR the provider blocks all verification attempts
- The email may still be valid - you just can't verify it via SMTP
- This is particularly common with Gmail, Outlook, Yahoo, and corporate domains

**Workarounds:**
1. Use `--show-errors` flag to see detailed connection errors
2. Run from a different network/VPS with a clean IP reputation
3. For bulk verification, consider using a paid email verification API
4. Check if the domain has valid MX records as a basic sanity check