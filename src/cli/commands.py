"""CLI interface for email tool."""
import click
import sys
import os
import tempfile
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from ..scraper.email_scraper import EmailScraper
from ..scraper.pdf_crawler import PDFCrawler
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
@click.option('--delay', default=2.0, help='Delay before request in seconds (avoid rate limiting)')
@click.option('--auto-pdfs', is_flag=True, default=True, help='Automatically search for PDFs if no emails found (default: enabled)')
def parse(url: str, timeout: int, delay: float, auto_pdfs: bool):
    """Scrape email addresses from a webpage.
    
    URL: Webpage URL to scrape for email addresses
    
    The tool includes a default 2-second delay to avoid triggering
    anti-scraping measures and looks in HTML, CSS, JavaScript, and
    obfuscated patterns like user[at]domain[dot]com.
    
    If no emails are found, automatically searches for PDFs on the page.
    """
    scraper = EmailScraper(timeout=timeout, delay=delay)
    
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
            
            # Auto-search for PDFs if enabled and no emails found
            if auto_pdfs:
                console.print("\n[cyan]→ Searching for PDFs on this page...[/cyan]\n")
                
                crawler = PDFCrawler(delay=delay, timeout=timeout, max_depth=1)
                
                try:
                    pdf_links = crawler.find_pdfs(url)
                    
                    if pdf_links:
                        console.print(f"[green]✓[/green] Found {len(pdf_links)} PDF(s). Processing...\n")
                        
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
                                console.print(f"  [red]→ Error processing PDF[/red]")
                        
                        if all_emails:
                            console.print()
                            console.print(Panel(
                                f"[bold green]{len(all_emails)}[/bold green] email(s) found in PDFs",
                                title="PDF Results"
                            ))
                            
                            console.print("\n[bold]Emails from PDFs:[/bold]\n")
                            
                            table = Table(show_header=True, header_style="bold cyan")
                            table.add_column("#", style="dim", width=4)
                            table.add_column("Email Address")
                            
                            for idx, email in enumerate(sorted(all_emails), 1):
                                table.add_row(str(idx), email)
                            
                            console.print(table)
                        else:
                            console.print("\n[yellow]No emails found in PDFs either.[/yellow]")
                    else:
                        console.print("[dim]No PDFs found on this page.[/dim]")
                finally:
                    crawler.close()
        
        console.print()
        
    except Exception as e:
        console.print(f"\n[red]Error:[/red] {str(e)}\n", style="bold")
        sys.exit(1)
    finally:
        scraper.close()


@cli.command()
@click.argument('filepath', type=click.Path(exists=True))
def parsefile(filepath: str):
    """Scrape email addresses from a local file.
    
    FILEPATH: Path to local file (supports .pdf, .docx, .txt, .html)
    
    Extracts emails from PDF documents, Word documents, text files,
    and HTML files. Also detects obfuscated email patterns.
    """
    scraper = EmailScraper()
    
    try:
        console.print(f"\n[cyan]Scraping emails from:[/cyan] {filepath}")
        
        result = scraper.scrape_file(filepath)
        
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
            console.print("\n[yellow]No email addresses found in this file.[/yellow]")
        
        console.print()
        
    except Exception as e:
        console.print(f"\n[red]Error:[/red] {str(e)}\n", style="bold")
        sys.exit(1)
    finally:
        scraper.close()


@cli.command()
@click.argument('url')
@click.option('--timeout', default=30, help='Request timeout in seconds')
@click.option('--delay', default=2.0, help='Delay between requests in seconds')
@click.option('--depth', default=1, help='Crawl depth: 1=current page only, 2=follow links once, etc.')
@click.option('--keep-pdfs', is_flag=True, help='Keep downloaded PDFs (saves to current directory)')
def crawlpdfs(url: str, timeout: int, delay: float, depth: int, keep_pdfs: bool):
    """Crawl website to find PDFs and extract emails.
    
    URL: Website URL to start crawling from
    
    Automatically finds all PDF links on the page (and linked pages if depth > 1),
    downloads them, extracts emails, then optionally deletes the PDFs.
    """
    crawler = PDFCrawler(delay=delay, timeout=timeout, max_depth=depth)
    scraper = EmailScraper()
    
    try:
        console.print(f"\n[cyan]Crawling for PDFs:[/cyan] {url}")
        console.print(f"[dim]Crawl depth: {depth} | Delay: {delay}s[/dim]\n")
        
        # Find PDFs
        with console.status("[bold cyan]Searching for PDFs..."):
            pdf_links = crawler.find_pdfs(url)
        
        if not pdf_links:
            console.print("[yellow]No PDF files found on this site.[/yellow]\n")
            return
        
        console.print(f"[green]✓[/green] Found {len(pdf_links)} PDF(s)\n")
        
        # Show found PDFs
        pdf_table = Table(show_header=True, header_style="bold cyan")
        pdf_table.add_column("#", style="dim", width=4)
        pdf_table.add_column("PDF Filename")
        pdf_table.add_column("Source Page", style="dim")
        
        for idx, pdf in enumerate(pdf_links, 1):
            pdf_table.add_row(str(idx), pdf.filename, pdf.source_page[:50] + "...")
        
        console.print(pdf_table)
        console.print()
        
        # Determine output directory
        output_dir = os.getcwd() if keep_pdfs else tempfile.gettempdir()
        
        # Download and process PDFs
        all_emails = set()
        
        console.print("[cyan]Downloading and extracting emails...[/cyan]\n")
        
        for idx, pdf_link in enumerate(pdf_links, 1):
            try:
                console.print(f"[dim]({idx}/{len(pdf_links)}) Processing {pdf_link.filename}...[/dim]")
                
                # Download PDF
                filepath = crawler.download_pdf(pdf_link, output_dir)
                
                # Extract emails
                result = scraper.scrape_file(filepath)
                all_emails.update(result.emails)
                
                console.print(f"  [green]→[/green] Found {result.total_found} email(s)")
                
                # Delete if not keeping
                if not keep_pdfs:
                    os.remove(filepath)
                
            except Exception as e:
                console.print(f"  [red]→ Error:[/red] {str(e)}")
        
        # Display final results
        console.print()
        console.print(Panel(
            f"[bold green]{len(all_emails)}[/bold green] unique email(s) found across all PDFs",
            title="Final Results"
        ))
        
        if all_emails:
            console.print("\n[bold]All Found Email Addresses:[/bold]\n")
            
            email_table = Table(show_header=True, header_style="bold cyan")
            email_table.add_column("#", style="dim", width=4)
            email_table.add_column("Email Address")
            
            for idx, email in enumerate(sorted(all_emails), 1):
                email_table.add_row(str(idx), email)
            
            console.print(email_table)
            
            # Offer to save
            console.print()
            if click.confirm("Save results to file?", default=True):
                filename = click.prompt("Filename", default="emails.txt")
                with open(filename, 'w') as f:
                    for email in sorted(all_emails):
                        f.write(f"{email}\n")
                console.print(f"[green]✓[/green] Saved to {filename}")
        
        if keep_pdfs:
            console.print(f"\n[dim]PDFs saved to: {output_dir}[/dim]")
        
        console.print()
        
    except Exception as e:
        console.print(f"\n[red]Error:[/red] {str(e)}\n", style="bold")
        sys.exit(1)
    finally:
        crawler.close()
        scraper.close()
    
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