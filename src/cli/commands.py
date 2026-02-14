"""CLI interface for email verifier tool."""
import click
import sys
from email import message_from_bytes
from ..fetcher.url_fetcher import URLFetcher
from ..parser.email_parser import EmailParser
from ..verifier.spf import SPFVerifier
from ..verifier.dkim import DKIMVerifier
from ..verifier.dmarc import DMARCVerifier
from ..verifier.dns_checks import DNSValidator
from ..reports.report_generator import ReportGenerator


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """Email Parser and Verification Tool
    
    Parse email structure or verify email authentication (SPF/DKIM/DMARC/DNS).
    """
    pass


@cli.command()
@click.argument('url')
@click.option('--timeout', default=30, help='Request timeout in seconds')
def parse(url: str, timeout: int):
    """Parse email from URL and display structure.
    
    URL: URL to fetch the email from (.eml file or raw email)
    """
    fetcher = URLFetcher(timeout=timeout)
    parser = EmailParser()
    reporter = ReportGenerator()
    
    try:
        # Fetch email
        click.echo(f"Fetching email from: {url}")
        msg = fetcher.fetch(url)
        
        # Parse email
        parsed_email = parser.parse(msg)
        
        # Generate report
        reporter.generate_parse_report(parsed_email, url)
        
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)
    finally:
        fetcher.close()


@cli.command()
@click.argument('url')
@click.option('--timeout', default=30, help='Request timeout in seconds')
@click.option('--skip-spf', is_flag=True, help='Skip SPF verification')
@click.option('--skip-dkim', is_flag=True, help='Skip DKIM verification')
@click.option('--skip-dmarc', is_flag=True, help='Skip DMARC verification')
@click.option('--skip-dns', is_flag=True, help='Skip DNS validation')
def verify(url: str, timeout: int, skip_spf: bool, skip_dkim: bool, skip_dmarc: bool, skip_dns: bool):
    """Verify email authentication from URL.
    
    URL: URL to fetch the email from (.eml file or raw email)
    
    Performs SPF, DKIM, DMARC, and DNS checks unless skipped.
    """
    fetcher = URLFetcher(timeout=timeout)
    parser = EmailParser()
    reporter = ReportGenerator()
    
    try:
        # Fetch email
        click.echo(f"Fetching email from: {url}")
        response = fetcher.session.get(url, timeout=timeout)
        response.raise_for_status()
        raw_email = response.content
        
        # Parse email
        msg = message_from_bytes(raw_email)
        parsed_email = parser.parse(msg)
        
        click.echo(f"Verifying email from: {parsed_email.from_addr}")
        
        # Run verification checks
        spf_result = None
        dkim_result = None
        dmarc_result = None
        dns_result = None
        
        if not skip_spf:
            click.echo("  Running SPF check...")
            spf_verifier = SPFVerifier()
            spf_result = spf_verifier.verify(parsed_email.from_domain)
        
        if not skip_dkim:
            click.echo("  Running DKIM check...")
            dkim_verifier = DKIMVerifier()
            dkim_result = dkim_verifier.verify(msg, raw_email)
        
        if not skip_dmarc:
            click.echo("  Running DMARC check...")
            dmarc_verifier = DMARCVerifier()
            dmarc_result = dmarc_verifier.verify(parsed_email.from_domain)
        
        if not skip_dns:
            click.echo("  Running DNS validation...")
            dns_validator = DNSValidator()
            dns_result = dns_validator.validate_domain(parsed_email.from_domain)
        
        # Generate report
        reporter.generate_verification_report(
            email=parsed_email,
            url=url,
            spf=spf_result,
            dkim=dkim_result,
            dmarc=dmarc_result,
            dns=dns_result
        )
        
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)
    finally:
        fetcher.close()


if __name__ == '__main__':
    cli()