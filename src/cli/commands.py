"""CLI interface for email tool."""
import click
import sys
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from ..scraper.email_scraper import EmailScraper
from ..verifier.email_verifier import EmailVerifier, EmailStatus
from .interactive import start_interactive


console = Console()


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """Email Scraper and Verifier Tool
    
    Parse emails from webpages or verify email addresses via SMTP.
    
    Run 'python main.py interactive' for an interactive menu interface.
    """
    pass


@cli.command()
def interactive():
    """Start interactive menu interface.
    
    Provides a visual menu to parse emails or verify addresses
    without typing commands each time.
    """
    start_interactive()


@cli.command()
@click.argument('url')
@click.option('--timeout', default=30, help='Request timeout in seconds')
def parse(url: str, timeout: int):
    """Scrape email addresses from a webpage.
    
    URL: Webpage URL to scrape for email addresses
    """
    scraper = EmailScraper(timeout=timeout)
    
    try:
        console.print(f"\n[cyan]Scraping emails from:[/cyan] {url}")
        
        result = scraper.scrape(url)
        
        # Display results
        console.print()
        console.print(Panel(
            f"[bold green]{result.total_found}[/bold green] email(s) found",
            title="Scrape Results"
        ))
        
        if result.emails:
            console.print("\n[bold]Found Email Addresses:[/bold]\n")
            
            table = Table(show_header=True, header_style="bold cyan")
            table.add_column("#", style="dim", width=4)
            table.add_column("Email Address")
            
            for idx, email in enumerate(result.emails, 1):
                table.add_row(str(idx), email)
            
            console.print(table)
        else:
            console.print("\n[yellow]No email addresses found on this page.[/yellow]")
        
        console.print()
        
    except Exception as e:
        console.print(f"\n[red]Error:[/red] {str(e)}\n", style="bold")
        sys.exit(1)
    finally:
        scraper.close()


@cli.command()
@click.argument('email')
@click.option('--timeout', default=10, help='SMTP connection timeout in seconds')
@click.option('--from-email', default='verify@example.com', help='Email to use in MAIL FROM command')
@click.option('--show-errors', is_flag=True, help='Show detailed connection errors')
def verify(email: str, timeout: int, from_email: str, show_errors: bool):
    """Verify if an email address exists via SMTP.
    
    EMAIL: Email address to verify
    
    Note: Some providers (Gmail, Outlook, etc.) block verification attempts
    using Spamhaus and similar spam filters. This may result in "UNKNOWN" status.
    """
    verifier = EmailVerifier(timeout=timeout, from_email=from_email)
    
    try:
        console.print(f"\n[cyan]Verifying email:[/cyan] {email}")
        console.print("[dim]Checking MX records and attempting SMTP connection...[/dim]\n")
        
        result = verifier.verify(email)
        
        # Determine panel color based on status
        if result.status == EmailStatus.VALID:
            status_color = "green"
            status_symbol = "✓"
        elif result.status == EmailStatus.INVALID:
            status_color = "red"
            status_symbol = "✗"
        elif result.status == EmailStatus.UNKNOWN:
            status_color = "yellow"
            status_symbol = "?"
        else:
            status_color = "dim"
            status_symbol = "!"
        
        # Display results
        console.print(Panel(
            f"[bold {status_color}]{status_symbol} {result.status.value.upper()}[/bold {status_color}]\n{result.reason}",
            title="Verification Result"
        ))
        
        # Details table
        details_table = Table(show_header=False, box=None)
        details_table.add_column("Field", style="bold")
        details_table.add_column("Value")
        
        details_table.add_row("Email", result.email)
        details_table.add_row("Status", result.status.value.upper())
        
        if result.mx_records:
            mx_list = "\n".join(f"  • {mx}" for mx in result.mx_records)
            details_table.add_row("MX Records", mx_list)
        else:
            details_table.add_row("MX Records", "[dim]None found[/dim]")
        
        console.print("\n[bold]Details:[/bold]\n")
        console.print(details_table)
        
        if show_errors or result.status == EmailStatus.UNKNOWN:
            console.print(f"\n[dim]{result.details}[/dim]\n")
        else:
            console.print()
        
        # Add helpful tip for UNKNOWN status
        if result.status == EmailStatus.UNKNOWN and "spam" in result.reason.lower():
            console.print("[yellow]💡 Tip:[/yellow] Many email providers block verification to prevent spam.")
            console.print("[yellow]   This doesn't mean the email is invalid - just that we can't verify it.[/yellow]\n")
        
    except Exception as e:
        console.print(f"\n[red]Error:[/red] {str(e)}\n", style="bold")
        sys.exit(1)


if __name__ == '__main__':
    cli()