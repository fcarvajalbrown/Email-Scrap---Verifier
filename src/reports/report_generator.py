"""Generate formatted reports for email verification results."""
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from typing import Optional
from ..parser.email_parser import ParsedEmail
from ..verifier.spf import SPFCheck, SPFResult
from ..verifier.dkim import DKIMCheck, DKIMResult
from ..verifier.dmarc import DMARCCheck, DMARCResult
from ..verifier.dns_checks import DNSCheck


class ReportGenerator:
    """Generates formatted reports for verification results."""
    
    def __init__(self):
        self.console = Console()
    
    def generate_parse_report(self, email: ParsedEmail, url: str):
        """
        Generate report for email parsing.
        
        Args:
            email: Parsed email data
            url: Source URL
        """
        self.console.print()
        self.console.print(Panel(f"[bold cyan]Email Parse Report[/bold cyan]\n[dim]{url}[/dim]"))
        
        # Basic info table
        basic_table = Table(title="Basic Information", show_header=False, box=None)
        basic_table.add_column("Field", style="bold")
        basic_table.add_column("Value")
        
        basic_table.add_row("From", email.from_addr)
        basic_table.add_row("Domain", email.from_domain)
        basic_table.add_row("To", ", ".join(email.to_addrs) if email.to_addrs else "N/A")
        basic_table.add_row("Subject", email.subject)
        basic_table.add_row("Date", str(email.date) if email.date else "N/A")
        basic_table.add_row("Message-ID", email.message_id or "N/A")
        
        self.console.print(basic_table)
        
        # Authentication headers
        if email.spf_header or email.dkim_header or email.auth_results:
            self.console.print("\n[bold]Authentication Headers:[/bold]")
            
            if email.spf_header:
                self.console.print(f"  [dim]Received-SPF:[/dim] {email.spf_header}")
            if email.dkim_header:
                self.console.print(f"  [dim]DKIM-Signature:[/dim] {email.dkim_header[:100]}...")
            if email.auth_results:
                self.console.print(f"  [dim]Authentication-Results:[/dim] {email.auth_results}")
        
        # Body preview
        self.console.print("\n[bold]Body Preview:[/bold]")
        if email.body_text:
            preview = email.body_text[:200].replace('\n', ' ').strip()
            self.console.print(f"  [dim]Text:[/dim] {preview}...")
        elif email.body_html:
            self.console.print(f"  [dim]HTML only[/dim] ({len(email.body_html)} characters)")
        else:
            self.console.print("  [dim]No body content[/dim]")
        
        self.console.print()
    
    def generate_verification_report(
        self,
        email: ParsedEmail,
        url: str,
        spf: Optional[SPFCheck] = None,
        dkim: Optional[DKIMCheck] = None,
        dmarc: Optional[DMARCCheck] = None,
        dns: Optional[DNSCheck] = None
    ):
        """
        Generate comprehensive verification report.
        
        Args:
            email: Parsed email data
            url: Source URL
            spf: SPF check result
            dkim: DKIM check result
            dmarc: DMARC check result
            dns: DNS check result
        """
        self.console.print()
        self.console.print(Panel(f"[bold cyan]Email Verification Report[/bold cyan]\n[dim]{url}[/dim]"))
        
        # Email info
        self.console.print(f"\n[bold]Email:[/bold] {email.from_addr}")
        self.console.print(f"[bold]Domain:[/bold] {email.from_domain}")
        self.console.print(f"[bold]Subject:[/bold] {email.subject}")
        
        # Summary table
        summary_table = Table(title="\nVerification Summary", show_header=True, box=None)
        summary_table.add_column("Check", style="bold")
        summary_table.add_column("Result", justify="center")
        summary_table.add_column("Status")
        
        if spf:
            summary_table.add_row(
                "SPF",
                self._get_result_symbol(spf.result.value),
                spf.result.value.upper()
            )
        
        if dkim:
            summary_table.add_row(
                "DKIM",
                self._get_result_symbol(dkim.result.value),
                dkim.result.value.upper()
            )
        
        if dmarc:
            summary_table.add_row(
                "DMARC",
                self._get_result_symbol(dmarc.result.value),
                dmarc.result.value.upper()
            )
        
        if dns:
            status = "PASS" if dns.has_mx else "FAIL"
            summary_table.add_row(
                "DNS (MX)",
                self._get_result_symbol(status.lower()),
                status
            )
        
        self.console.print(summary_table)
        
        # Detailed results
        if spf:
            self.console.print(f"\n[bold]SPF Check:[/bold]")
            self.console.print(Panel(spf.details, title=f"Result: {spf.result.value.upper()}", border_style="blue"))
        
        if dkim:
            self.console.print(f"\n[bold]DKIM Check:[/bold]")
            self.console.print(Panel(dkim.details, title=f"Result: {dkim.result.value.upper()}", border_style="blue"))
        
        if dmarc:
            self.console.print(f"\n[bold]DMARC Check:[/bold]")
            self.console.print(Panel(dmarc.details, title=f"Result: {dmarc.result.value.upper()}", border_style="blue"))
        
        if dns:
            self.console.print(f"\n[bold]DNS Validation:[/bold]")
            self.console.print(Panel(dns.details, title="DNS Records", border_style="blue"))
        
        self.console.print()
    
    def _get_result_symbol(self, result: str) -> str:
        """Get colored symbol for result."""
        if result in ['pass']:
            return "[green]✓[/green]"
        elif result in ['fail', 'permerror']:
            return "[red]✗[/red]"
        elif result in ['none', 'neutral']:
            return "[yellow]○[/yellow]"
        else:
            return "[dim]?[/dim]"