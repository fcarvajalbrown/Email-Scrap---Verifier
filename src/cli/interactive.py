"""Interactive menu interface for email tool."""
import click
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table
from ..scraper.email_scraper import EmailScraper
from ..verifier.email_verifier import EmailVerifier, EmailStatus


console = Console()

COPYLEFT_LOGO = """
[cyan]
     ████████  
   ██        ██
  ██          ██
 ██    ████    ██
██    ██  ██    ██
██         ██   ██
██         ██   ██
██    ██  ██    ██
 ██    ████    ██
  ██          ██
   ██        ██
     ████████
[/cyan]
[bold cyan]Email Scrap + Verifier[/bold cyan] [dim]v1.0.0[/dim]
[dim]Copyleft (ɔ) 2024 - Felipe Carvajal Brown[/dim]
"""


class InteractiveMenu:
    """Interactive menu for email tool operations."""
    
    def __init__(self):
        self.running = True
    
    def show_logo(self):
        """Display copyleft logo."""
        console.clear()
        console.print(COPYLEFT_LOGO)
        console.print()
    
    def show_menu(self):
        """Display main menu options."""
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Option", style="bold cyan", width=4)
        table.add_column("Description")
        
        table.add_row("1", "Parse emails from webpage")
        table.add_row("2", "Verify email address")
        table.add_row("3", "About / Help")
        table.add_row("0", "Exit")
        
        console.print(Panel(table, title="[bold]Main Menu[/bold]", border_style="cyan"))
        console.print()
    
    def parse_emails(self):
        """Handle email parsing flow."""
        console.print("\n[bold cyan]═══ Parse Emails from Webpage ═══[/bold cyan]\n")
        
        url = Prompt.ask("[cyan]Enter webpage URL[/cyan]")
        
        if not url:
            console.print("[yellow]No URL provided[/yellow]\n")
            return
        
        timeout = Prompt.ask("[cyan]Timeout (seconds)[/cyan]", default="30")
        
        try:
            timeout_int = int(timeout)
        except ValueError:
            timeout_int = 30
        
        scraper = EmailScraper(timeout=timeout_int)
        
        try:
            console.print(f"\n[dim]Fetching and parsing {url}...[/dim]\n")
            
            result = scraper.scrape(url)
            
            # Display results
            console.print(Panel(
                f"[bold green]{result.total_found}[/bold green] email(s) found",
                title="Results"
            ))
            
            if result.emails:
                console.print("\n[bold]Found Email Addresses:[/bold]\n")
                
                table = Table(show_header=True, header_style="bold cyan")
                table.add_column("#", style="dim", width=4)
                table.add_column("Email Address")
                
                for idx, email in enumerate(result.emails, 1):
                    table.add_row(str(idx), email)
                
                console.print(table)
                
                # Ask if user wants to copy results
                console.print()
                if Confirm.ask("[cyan]Save results to file?[/cyan]", default=False):
                    filename = Prompt.ask("[cyan]Filename[/cyan]", default="emails.txt")
                    with open(filename, 'w') as f:
                        for email in result.emails:
                            f.write(f"{email}\n")
                    console.print(f"[green]✓[/green] Saved to {filename}")
            else:
                console.print("\n[yellow]No email addresses found[/yellow]")
            
            console.print()
            
        except Exception as e:
            console.print(f"\n[red]Error:[/red] {str(e)}\n")
        finally:
            scraper.close()
    
    def verify_email(self):
        """Handle email verification flow."""
        console.print("\n[bold cyan]═══ Verify Email Address ═══[/bold cyan]\n")
        
        email = Prompt.ask("[cyan]Enter email address[/cyan]")
        
        if not email:
            console.print("[yellow]No email provided[/yellow]\n")
            return
        
        timeout = Prompt.ask("[cyan]Timeout (seconds)[/cyan]", default="10")
        from_email = Prompt.ask("[cyan]MAIL FROM address[/cyan]", default="verify@example.com")
        
        try:
            timeout_int = int(timeout)
        except ValueError:
            timeout_int = 10
        
        verifier = EmailVerifier(timeout=timeout_int, from_email=from_email)
        
        try:
            console.print(f"\n[dim]Verifying {email}...[/dim]\n")
            
            result = verifier.verify(email)
            
            # Determine status display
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
            
            # Display result
            console.print(Panel(
                f"[bold {status_color}]{status_symbol} {result.status.value.upper()}[/bold {status_color}]\n{result.reason}",
                title="Verification Result"
            ))
            
            # Details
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
            
            # Show errors if blocked
            if result.status == EmailStatus.UNKNOWN and "spam" in result.reason.lower():
                console.print(f"\n[dim]{result.details}[/dim]")
                console.print("\n[yellow]💡 Tip:[/yellow] Many providers block verification to prevent spam.")
                console.print("[yellow]   This doesn't mean the email is invalid.[/yellow]")
            
            console.print()
            
        except Exception as e:
            console.print(f"\n[red]Error:[/red] {str(e)}\n")
    
    def show_about(self):
        """Show about/help information."""
        console.print("\n[bold cyan]═══ About Email Tool ═══[/bold cyan]\n")
        
        about_text = """[bold]Email Tool - Copyleft Software[/bold]

This tool provides two main functions:

[cyan]1. Parse[/cyan] - Scrape email addresses from webpages
   • Extracts emails using regex pattern matching
   • Filters out common false positives
   • Exports results to file

[cyan]2. Verify[/cyan] - Check if email addresses exist
   • Validates email format
   • Looks up MX (mail) records
   • Attempts SMTP connection
   • Reports: VALID, INVALID, or UNKNOWN

[yellow]Note:[/yellow] Many providers block SMTP verification using
Spamhaus and similar spam filters. This may result in
UNKNOWN status even for valid emails.

[dim]Copyleft (ɔ) 2024 - Free to use, modify, and distribute[/dim]
"""
        console.print(Panel(about_text, border_style="cyan"))
        console.print()
    
    def run(self):
        """Run the interactive menu loop."""
        while self.running:
            self.show_logo()
            self.show_menu()
            
            choice = Prompt.ask(
                "[bold cyan]Select option[/bold cyan]",
                choices=["0", "1", "2", "3"],
                default="0"
            )
            
            if choice == "1":
                self.parse_emails()
                console.print()
                Prompt.ask("[dim]Press Enter to continue[/dim]", default="")
            elif choice == "2":
                self.verify_email()
                console.print()
                Prompt.ask("[dim]Press Enter to continue[/dim]", default="")
            elif choice == "3":
                self.show_about()
                Prompt.ask("[dim]Press Enter to continue[/dim]", default="")
            elif choice == "0":
                console.print("\n[cyan]Goodbye![/cyan]\n")
                self.running = False


def start_interactive():
    """Entry point for interactive menu."""
    menu = InteractiveMenu()
    menu.run()