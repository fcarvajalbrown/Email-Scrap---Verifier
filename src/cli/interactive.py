"""Interactive menu interface for email tool."""
import click
import os
import tempfile
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table
from ..scraper.email_scraper import EmailScraper
from ..scraper.pdf_crawler import PDFCrawler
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
[bold cyan]Email Tool[/bold cyan] [dim]v1.0.0[/dim]
[dim]Copyleft (ɔ) 2026 - Felipe Carvajal Brown[/dim]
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
        
        table.add_row("1", "Parse/scrape emails (web, file, or PDFs)")
        table.add_row("2", "Verify email address")
        table.add_row("3", "About / Help")
        table.add_row("0", "Exit")
        
        console.print(Panel(table, title="[bold]Main Menu[/bold]", border_style="cyan"))
        console.print()
    
    def parse_emails_unified(self):
        """Handle unified email parsing flow - web, file, or PDF crawling."""
        console.print("\n[bold cyan]═══ Parse/Scrape Emails ═══[/bold cyan]\n")
        
        # Ask what type of input
        console.print("[bold]What would you like to parse?[/bold]\n")
        parse_type = Prompt.ask(
            "[cyan]Choose source[/cyan]",
            choices=["web", "file", "pdfs"],
            default="web"
        )
        console.print()
        
        if parse_type == "web":
            self._parse_from_web()
        elif parse_type == "file":
            self._parse_from_file()
        elif parse_type == "pdfs":
            self._crawl_pdfs()
    
    def _parse_from_web(self):
        """Parse emails from webpage."""
        url = Prompt.ask("[cyan]Enter webpage URL[/cyan]")
        
        if not url:
            console.print("[yellow]No URL provided[/yellow]\n")
            return
        
        timeout = Prompt.ask("[cyan]Timeout (seconds)[/cyan]", default="30")
        delay = Prompt.ask("[cyan]Delay before request (seconds)[/cyan]", default="2.0")
        
        try:
            timeout_int = int(timeout)
        except ValueError:
            timeout_int = 30
        
        try:
            delay_float = float(delay)
        except ValueError:
            delay_float = 2.0
        
        scraper = EmailScraper(timeout=timeout_int, delay=delay_float)
        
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
                console.print("\n[yellow]No email addresses found on page.[/yellow]")
                
                # Ask if user wants to search for PDFs
                if Confirm.ask("[cyan]Search for PDFs on this page?[/cyan]", default=True):
                    console.print("\n[dim]Searching for PDFs...[/dim]\n")
                    
                    crawler = PDFCrawler(delay=delay_float, timeout=timeout_int, max_depth=1)
                    
                    try:
                        pdf_links = crawler.find_pdfs(url)
                        
                        if pdf_links:
                            console.print(f"[green]✓[/green] Found {len(pdf_links)} PDF(s)\n")
                            
                            all_emails = set()
                            output_dir = tempfile.gettempdir()
                            
                            for idx, pdf_link in enumerate(pdf_links, 1):
                                try:
                                    console.print(f"[dim]({idx}/{len(pdf_links)}) {pdf_link.filename}...[/dim]")
                                    filepath = crawler.download_pdf(pdf_link, output_dir)
                                    pdf_result = scraper.scrape_file(filepath)
                                    all_emails.update(pdf_result.emails)
                                    console.print(f"  [green]→[/green] {pdf_result.total_found} email(s)")
                                    os.remove(filepath)
                                except Exception:
                                    console.print(f"  [red]→ Error[/red]")
                            
                            if all_emails:
                                console.print()
                                console.print(Panel(
                                    f"[bold green]{len(all_emails)}[/bold green] email(s) in PDFs",
                                    title="PDF Results"
                                ))
                                
                                console.print("\n[bold]Emails from PDFs:[/bold]\n")
                                
                                table = Table(show_header=True, header_style="bold cyan")
                                table.add_column("#", style="dim", width=4)
                                table.add_column("Email Address")
                                
                                for idx, email in enumerate(sorted(all_emails), 1):
                                    table.add_row(str(idx), email)
                                
                                console.print(table)
                                
                                console.print()
                                if Confirm.ask("[cyan]Save results to file?[/cyan]", default=False):
                                    filename = Prompt.ask("[cyan]Filename[/cyan]", default="emails.txt")
                                    with open(filename, 'w') as f:
                                        for email in sorted(all_emails):
                                            f.write(f"{email}\n")
                                    console.print(f"[green]✓[/green] Saved to {filename}")
                        else:
                            console.print("[dim]No PDFs found.[/dim]")
                    finally:
                        crawler.close()
            
            console.print()
            
        except Exception as e:
            console.print(f"\n[red]Error:[/red] {str(e)}\n")
        finally:
            scraper.close()
    
    def _parse_from_file(self):
        """Parse emails from local file."""
        filepath = Prompt.ask("[cyan]Enter file path[/cyan]")
        
        if not filepath:
            console.print("[yellow]No file path provided[/yellow]\n")
            return
        
        scraper = EmailScraper()
        
        try:
            console.print(f"\n[dim]Reading and parsing {filepath}...[/dim]")
            console.print(f"[dim]Supported formats: PDF, DOCX, TXT, HTML[/dim]\n")
            
            result = scraper.scrape_file(filepath)
            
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
                
                # Ask if user wants to save results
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
    
    def _crawl_pdfs(self):
        """Crawl website for PDFs."""
        url = Prompt.ask("[cyan]Enter website URL[/cyan]")
        
        if not url:
            console.print("[yellow]No URL provided[/yellow]\n")
            return
        
        delay = Prompt.ask("[cyan]Delay between requests (seconds)[/cyan]", default="2.0")
        depth = Prompt.ask("[cyan]Crawl depth (1=current page only, 2=follow links)[/cyan]", default="1")
        keep_pdfs = Confirm.ask("[cyan]Keep downloaded PDFs?[/cyan]", default=False)
        
        try:
            delay_float = float(delay)
        except ValueError:
            delay_float = 2.0
        
        try:
            depth_int = int(depth)
        except ValueError:
            depth_int = 1
        
        crawler = PDFCrawler(delay=delay_float, max_depth=depth_int)
        scraper = EmailScraper()
        
        try:
            console.print(f"\n[dim]Crawling {url} for PDFs...[/dim]\n")
            
            # Find PDFs
            pdf_links = crawler.find_pdfs(url)
            
            if not pdf_links:
                console.print("[yellow]No PDF files found[/yellow]\n")
                return
            
            console.print(f"[green]✓[/green] Found {len(pdf_links)} PDF(s)\n")
            
            # Show PDFs
            pdf_table = Table(show_header=True, header_style="bold cyan")
            pdf_table.add_column("#", style="dim", width=4)
            pdf_table.add_column("PDF Filename")
            
            for idx, pdf in enumerate(pdf_links, 1):
                pdf_table.add_row(str(idx), pdf.filename)
            
            console.print(pdf_table)
            console.print()
            
            # Download and process
            output_dir = os.getcwd() if keep_pdfs else tempfile.gettempdir()
            all_emails = set()
            
            console.print("[cyan]Processing PDFs...[/cyan]\n")
            
            for idx, pdf_link in enumerate(pdf_links, 1):
                try:
                    console.print(f"[dim]({idx}/{len(pdf_links)}) {pdf_link.filename}...[/dim]")
                    
                    filepath = crawler.download_pdf(pdf_link, output_dir)
                    result = scraper.scrape_file(filepath)
                    all_emails.update(result.emails)
                    
                    console.print(f"  [green]→[/green] {result.total_found} email(s)")
                    
                    if not keep_pdfs:
                        os.remove(filepath)
                        
                except Exception as e:
                    console.print(f"  [red]→ Error[/red]")
            
            # Results
            console.print()
            console.print(Panel(
                f"[bold green]{len(all_emails)}[/bold green] unique email(s) found",
                title="Results"
            ))
            
            if all_emails:
                console.print("\n[bold]All Found Email Addresses:[/bold]\n")
                
                table = Table(show_header=True, header_style="bold cyan")
                table.add_column("#", style="dim", width=4)
                table.add_column("Email Address")
                
                for idx, email in enumerate(sorted(all_emails), 1):
                    table.add_row(str(idx), email)
                
                console.print(table)
                
                console.print()
                if Confirm.ask("[cyan]Save results to file?[/cyan]", default=False):
                    filename = Prompt.ask("[cyan]Filename[/cyan]", default="emails.txt")
                    with open(filename, 'w') as f:
                        for email in sorted(all_emails):
                            f.write(f"{email}\n")
                    console.print(f"[green]✓[/green] Saved to {filename}")
            
            if keep_pdfs:
                console.print(f"\n[dim]PDFs saved to: {output_dir}[/dim]")
            
            console.print()
            
        except Exception as e:
            console.print(f"\n[red]Error:[/red] {str(e)}\n")
        finally:
            crawler.close()
            scraper.close()
        """Handle email parsing flow."""
        console.print("\n[bold cyan]═══ Parse Emails from Webpage ═══[/bold cyan]\n")
        
        url = Prompt.ask("[cyan]Enter webpage URL[/cyan]")
        
        if not url:
            console.print("[yellow]No URL provided[/yellow]\n")
            return
        
        timeout = Prompt.ask("[cyan]Timeout (seconds)[/cyan]", default="30")
        delay = Prompt.ask("[cyan]Delay before request (seconds)[/cyan]", default="2.0")
        
        try:
            timeout_int = int(timeout)
        except ValueError:
            timeout_int = 30
        
        try:
            delay_float = float(delay)
        except ValueError:
            delay_float = 2.0
        
        scraper = EmailScraper(timeout=timeout_int, delay=delay_float)
        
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
                console.print("\n[yellow]No email addresses found on page.[/yellow]")
                
                # Ask if user wants to search for PDFs
                if Confirm.ask("[cyan]Search for PDFs on this page?[/cyan]", default=True):
                    console.print("\n[dim]Searching for PDFs...[/dim]\n")
                    
                    crawler = PDFCrawler(delay=delay_float, timeout=timeout_int, max_depth=1)
                    
                    try:
                        pdf_links = crawler.find_pdfs(url)
                        
                        if pdf_links:
                            console.print(f"[green]✓[/green] Found {len(pdf_links)} PDF(s)\n")
                            
                            all_emails = set()
                            output_dir = tempfile.gettempdir()
                            
                            for idx, pdf_link in enumerate(pdf_links, 1):
                                try:
                                    console.print(f"[dim]({idx}/{len(pdf_links)}) {pdf_link.filename}...[/dim]")
                                    filepath = crawler.download_pdf(pdf_link, output_dir)
                                    pdf_result = scraper.scrape_file(filepath)
                                    all_emails.update(pdf_result.emails)
                                    console.print(f"  [green]→[/green] {pdf_result.total_found} email(s)")
                                    os.remove(filepath)
                                except Exception:
                                    console.print(f"  [red]→ Error[/red]")
                            
                            if all_emails:
                                console.print()
                                console.print(Panel(
                                    f"[bold green]{len(all_emails)}[/bold green] email(s) in PDFs",
                                    title="PDF Results"
                                ))
                                
                                console.print("\n[bold]Emails from PDFs:[/bold]\n")
                                
                                table = Table(show_header=True, header_style="bold cyan")
                                table.add_column("#", style="dim", width=4)
                                table.add_column("Email Address")
                                
                                for idx, email in enumerate(sorted(all_emails), 1):
                                    table.add_row(str(idx), email)
                                
                                console.print(table)
                                
                                console.print()
                                if Confirm.ask("[cyan]Save results to file?[/cyan]", default=False):
                                    filename = Prompt.ask("[cyan]Filename[/cyan]", default="emails.txt")
                                    with open(filename, 'w') as f:
                                        for email in sorted(all_emails):
                                            f.write(f"{email}\n")
                                    console.print(f"[green]✓[/green] Saved to {filename}")
                        else:
                            console.print("[dim]No PDFs found.[/dim]")
                    finally:
                        crawler.close()
            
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

[cyan]1. Parse/Scrape[/cyan] - Extract emails from multiple sources
   • Webpages - Scrapes HTML, CSS, JavaScript
   • Local files - PDF, DOCX, TXT, HTML
   • PDF Crawler - Auto-finds and downloads PDFs from websites
   • Detects obfuscated patterns (user[at]domain[dot]com)
   • Auto-fallback: searches for PDFs if webpage has no emails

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
                self.parse_emails_unified()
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