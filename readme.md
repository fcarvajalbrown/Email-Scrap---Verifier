# Email Verifier CLI

Email parser and verification tool with SPF, DKIM, DMARC, and DNS validation.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

The tool provides two separate commands:

### 1. Parse Email (`parse`)

Parse email structure and display headers, body, and metadata:

```bash
python main.py parse <URL>
```

**Options:**
- `--timeout INT` - Request timeout in seconds (default: 30)

**Example:**
```bash
python main.py parse https://example.com/email.eml
```

### 2. Verify Email (`verify`)

Run authentication checks (SPF, DKIM, DMARC, DNS):

```bash
python main.py verify <URL>
```

**Options:**
- `--timeout INT` - Request timeout in seconds (default: 30)
- `--skip-spf` - Skip SPF verification
- `--skip-dkim` - Skip DKIM verification
- `--skip-dmarc` - Skip DMARC verification
- `--skip-dns` - Skip DNS validation

**Example:**
```bash
# Run all checks
python main.py verify https://example.com/email.eml

# Skip specific checks
python main.py verify --skip-dkim --skip-dmarc https://example.com/email.eml
```

## Architecture

```
email-verifier/
├── src/
│   ├── fetcher/          # URL fetching
│   │   └── url_fetcher.py
│   ├── parser/           # Email parsing
│   │   └── email_parser.py
│   ├── verifier/         # Authentication checks
│   │   ├── spf.py
│   │   ├── dkim.py
│   │   ├── dmarc.py
│   │   └── dns_checks.py
│   ├── reports/          # Report generation
│   │   └── report_generator.py
│   └── cli/              # CLI commands
│       └── commands.py
├── main.py               # Entry point
└── requirements.txt
```

## Verification Checks

### SPF (Sender Policy Framework)
- Validates SPF record existence
- Checks DNS TXT records for SPF policy
- Reports SPF record syntax and configuration

### DKIM (DomainKeys Identified Mail)
- Verifies DKIM signature in email headers
- Validates signature against public key in DNS
- Reports domain and selector information

### DMARC (Domain-based Message Authentication)
- Checks DMARC policy at `_dmarc.domain`
- Reports policy (none/quarantine/reject)
- Shows alignment requirements and reporting addresses

### DNS Validation
- Validates MX records for sender domain
- Checks A record existence
- Reports mail server configuration