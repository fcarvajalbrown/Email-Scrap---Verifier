"""Scrape email addresses from webpages."""
import re
import requests
from typing import Set, List
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse


@dataclass
class ScrapedEmails:
    """Result of email scraping."""
    url: str
    emails: List[str]
    total_found: int


class EmailScraper:
    """Scrapes email addresses from web pages."""
    
    # Regex pattern for email addresses
    EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def scrape(self, url: str) -> ScrapedEmails:
        """
        Scrape email addresses from a URL.
        
        Args:
            url: URL to scrape
            
        Returns:
            ScrapedEmails with found email addresses
            
        Raises:
            requests.RequestException: If fetch fails
        """
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        
        # Extract emails from page content
        emails = self._extract_emails(response.text)
        
        # Remove duplicates and sort
        unique_emails = sorted(list(emails))
        
        return ScrapedEmails(
            url=url,
            emails=unique_emails,
            total_found=len(unique_emails)
        )
    
    def _extract_emails(self, text: str) -> Set[str]:
        """
        Extract email addresses from text using regex.
        
        Args:
            text: HTML or text content
            
        Returns:
            Set of unique email addresses
        """
        emails = set()
        
        # Find all email patterns
        matches = re.findall(self.EMAIL_PATTERN, text)
        
        for email in matches:
            # Basic filtering
            email_lower = email.lower()
            
            # Skip common false positives
            if self._is_valid_email(email_lower):
                emails.add(email_lower)
        
        return emails
    
    def _is_valid_email(self, email: str) -> bool:
        """
        Filter out common false positives.
        
        Args:
            email: Email address to validate
            
        Returns:
            True if likely a valid email
        """
        # Skip image files and common extensions
        invalid_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.css', '.js', '.svg']
        if any(email.endswith(ext) for ext in invalid_extensions):
            return False
        
        # Skip emails with common placeholder patterns
        placeholders = ['example.com', 'test.com', 'domain.com', 'email.com']
        if any(placeholder in email for placeholder in placeholders):
            return False
        
        # Must have proper structure
        if email.count('@') != 1:
            return False
        
        local, domain = email.split('@')
        
        # Local part shouldn't be empty or too short
        if len(local) < 1:
            return False
        
        # Domain should have at least one dot
        if '.' not in domain:
            return False
        
        return True
    
    def close(self):
        """Close the session."""
        self.session.close()