"""Scrape email addresses from webpages."""
import re
import requests
import time
import os
from typing import Set, List
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import PyPDF2
from docx import Document


@dataclass
class ScrapedEmails:
    """Result of email scraping."""
    url: str
    emails: List[str]
    total_found: int


class EmailScraper:
    """Scrapes email addresses from web pages and files."""
    
    # Regex pattern for email addresses
    EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    
    def __init__(self, timeout: int = 30, delay: float = 2.0):
        """
        Initialize email scraper.
        
        Args:
            timeout: Request timeout in seconds
            delay: Delay between requests in seconds (helps avoid rate limiting)
        """
        self.timeout = timeout
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
    
    def scrape_file(self, filepath: str) -> ScrapedEmails:
        """
        Scrape email addresses from a local file.
        
        Args:
            filepath: Path to local file (PDF, DOCX, TXT, HTML)
            
        Returns:
            ScrapedEmails with found email addresses
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file type is not supported
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")
        
        # Determine file type by extension
        ext = os.path.splitext(filepath)[1].lower()
        
        emails = set()
        
        if ext == '.pdf':
            emails = self._scrape_pdf(filepath)
        elif ext == '.docx':
            emails = self._scrape_docx(filepath)
        elif ext in ['.txt', '.text']:
            emails = self._scrape_txt(filepath)
        elif ext in ['.html', '.htm']:
            emails = self._scrape_html_file(filepath)
        else:
            raise ValueError(f"Unsupported file type: {ext}. Supported: .pdf, .docx, .txt, .html")
        
        # Remove duplicates and sort
        unique_emails = sorted(list(emails))
        
        return ScrapedEmails(
            url=filepath,
            emails=unique_emails,
            total_found=len(unique_emails)
        )
    
    def _scrape_pdf(self, filepath: str) -> Set[str]:
        """Extract emails from PDF file."""
        emails = set()
        
        try:
            with open(filepath, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page in pdf_reader.pages:
                    text = page.extract_text()
                    if text:
                        emails.update(self._extract_emails(text))
                        emails.update(self._extract_obfuscated_emails(text))
        except Exception as e:
            raise ValueError(f"Error reading PDF: {str(e)}")
        
        return emails
    
    def _scrape_docx(self, filepath: str) -> Set[str]:
        """Extract emails from DOCX file."""
        emails = set()
        
        try:
            doc = Document(filepath)
            
            # Extract from paragraphs
            for paragraph in doc.paragraphs:
                emails.update(self._extract_emails(paragraph.text))
                emails.update(self._extract_obfuscated_emails(paragraph.text))
            
            # Extract from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        emails.update(self._extract_emails(cell.text))
                        emails.update(self._extract_obfuscated_emails(cell.text))
        except Exception as e:
            raise ValueError(f"Error reading DOCX: {str(e)}")
        
        return emails
    
    def _scrape_txt(self, filepath: str) -> Set[str]:
        """Extract emails from text file."""
        emails = set()
        
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as file:
                text = file.read()
                emails.update(self._extract_emails(text))
                emails.update(self._extract_obfuscated_emails(text))
        except Exception as e:
            raise ValueError(f"Error reading text file: {str(e)}")
        
        return emails
    
    def _scrape_html_file(self, filepath: str) -> Set[str]:
        """Extract emails from HTML file."""
        emails = set()
        
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as file:
                html_content = file.read()
                soup = BeautifulSoup(html_content, 'html.parser')
                
                # Same extraction logic as web scraping
                text_content = soup.get_text(separator=' ')
                emails.update(self._extract_emails(text_content))
                
                # Extract from attributes
                for tag in soup.find_all(True):
                    for attr_name, attr_value in tag.attrs.items():
                        if isinstance(attr_value, str):
                            emails.update(self._extract_emails(attr_value))
                        elif isinstance(attr_value, list):
                            for val in attr_value:
                                if isinstance(val, str):
                                    emails.update(self._extract_emails(val))
                
                # Extract from style and script tags
                for style_tag in soup.find_all('style'):
                    if style_tag.string:
                        emails.update(self._extract_emails(style_tag.string))
                
                for script_tag in soup.find_all('script'):
                    if script_tag.string:
                        emails.update(self._extract_emails(script_tag.string))
                        emails.update(self._extract_obfuscated_emails(script_tag.string))
        except Exception as e:
            raise ValueError(f"Error reading HTML file: {str(e)}")
        
        return emails
    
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
        # Add delay to avoid triggering rate limits
        time.sleep(self.delay)
        
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        
        # Parse HTML to extract all text and attributes
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract emails from multiple sources
        emails = set()
        
        # 1. Extract from visible text
        text_content = soup.get_text(separator=' ')
        emails.update(self._extract_emails(text_content))
        
        # 2. Extract from HTML attributes (href, data-*, etc.)
        for tag in soup.find_all(True):
            # Check all attributes
            for attr_name, attr_value in tag.attrs.items():
                if isinstance(attr_value, str):
                    emails.update(self._extract_emails(attr_value))
                elif isinstance(attr_value, list):
                    for val in attr_value:
                        if isinstance(val, str):
                            emails.update(self._extract_emails(val))
        
        # 3. Extract from inline CSS and style tags
        for style_tag in soup.find_all('style'):
            if style_tag.string:
                emails.update(self._extract_emails(style_tag.string))
        
        # 4. Extract from JavaScript/script tags (emails might be obfuscated there)
        for script_tag in soup.find_all('script'):
            if script_tag.string:
                emails.update(self._extract_emails(script_tag.string))
                # Also check for obfuscated patterns like "user" + "@" + "domain.com"
                emails.update(self._extract_obfuscated_emails(script_tag.string))
        
        # 5. Extract from comments (sometimes emails are hidden there)
        for comment in soup.find_all(string=lambda text: isinstance(text, str)):
            emails.update(self._extract_emails(str(comment)))
        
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
    
    def _extract_obfuscated_emails(self, text: str) -> Set[str]:
        """
        Extract obfuscated email addresses from JavaScript code.
        Common patterns: "user" + "@" + "domain.com" or user[at]domain[dot]com
        
        Args:
            text: JavaScript or text content
            
        Returns:
            Set of unique email addresses
        """
        emails = set()
        
        # Pattern 1: [at] and [dot] replacements
        at_dot_pattern = r'\b([A-Za-z0-9._%+-]+)\s*\[at\]\s*([A-Za-z0-9.-]+)\s*\[dot\]\s*([A-Z|a-z]{2,})\b'
        matches = re.findall(at_dot_pattern, text, re.IGNORECASE)
        for match in matches:
            email = f"{match[0]}@{match[1]}.{match[2]}".lower()
            if self._is_valid_email(email):
                emails.add(email)
        
        # Pattern 2: (at) and (dot) replacements
        at_dot_pattern2 = r'\b([A-Za-z0-9._%+-]+)\s*\(at\)\s*([A-Za-z0-9.-]+)\s*\(dot\)\s*([A-Z|a-z]{2,})\b'
        matches = re.findall(at_dot_pattern2, text, re.IGNORECASE)
        for match in matches:
            email = f"{match[0]}@{match[1]}.{match[2]}".lower()
            if self._is_valid_email(email):
                emails.add(email)
        
        # Pattern 3: HTML entities &#64; for @
        entity_pattern = text.replace('&#64;', '@').replace('&#46;', '.')
        emails.update(self._extract_emails(entity_pattern))
        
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
        invalid_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.css', '.js', '.svg', '.woff', '.ttf', '.eot']
        if any(email.endswith(ext) for ext in invalid_extensions):
            return False
        
        # Skip emails with common placeholder patterns
        placeholders = ['example.com', 'test.com', 'domain.com', 'email.com', 'yoursite.com', 'yourdomain.com']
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
        
        # Skip very short domains (likely false positives)
        if len(domain) < 4:
            return False
        
        return True
    
    def close(self):
        """Close the session."""
        self.session.close()
        """
        Scrape email addresses from a URL.
        
        Args:
            url: URL to scrape
            
        Returns:
            ScrapedEmails with found email addresses
            
        Raises:
            requests.RequestException: If fetch fails
        """
        # Add delay to avoid triggering rate limits
        time.sleep(self.delay)
        
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        
        # Parse HTML to extract all text and attributes
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract emails from multiple sources
        emails = set()
        
        # 1. Extract from visible text
        text_content = soup.get_text(separator=' ')
        emails.update(self._extract_emails(text_content))
        
        # 2. Extract from HTML attributes (href, data-*, etc.)
        for tag in soup.find_all(True):
            # Check all attributes
            for attr_name, attr_value in tag.attrs.items():
                if isinstance(attr_value, str):
                    emails.update(self._extract_emails(attr_value))
                elif isinstance(attr_value, list):
                    for val in attr_value:
                        if isinstance(val, str):
                            emails.update(self._extract_emails(val))
        
        # 3. Extract from inline CSS and style tags
        for style_tag in soup.find_all('style'):
            if style_tag.string:
                emails.update(self._extract_emails(style_tag.string))
        
        # 4. Extract from JavaScript/script tags (emails might be obfuscated there)
        for script_tag in soup.find_all('script'):
            if script_tag.string:
                emails.update(self._extract_emails(script_tag.string))
                # Also check for obfuscated patterns like "user" + "@" + "domain.com"
                emails.update(self._extract_obfuscated_emails(script_tag.string))
        
        # 5. Extract from comments (sometimes emails are hidden there)
        for comment in soup.find_all(string=lambda text: isinstance(text, str)):
            emails.update(self._extract_emails(str(comment)))
        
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
    
    def _extract_obfuscated_emails(self, text: str) -> Set[str]:
        """
        Extract obfuscated email addresses from JavaScript code.
        Common patterns: "user" + "@" + "domain.com" or user[at]domain[dot]com
        
        Args:
            text: JavaScript or text content
            
        Returns:
            Set of unique email addresses
        """
        emails = set()
        
        # Pattern 1: [at] and [dot] replacements
        at_dot_pattern = r'\b([A-Za-z0-9._%+-]+)\s*\[at\]\s*([A-Za-z0-9.-]+)\s*\[dot\]\s*([A-Z|a-z]{2,})\b'
        matches = re.findall(at_dot_pattern, text, re.IGNORECASE)
        for match in matches:
            email = f"{match[0]}@{match[1]}.{match[2]}".lower()
            if self._is_valid_email(email):
                emails.add(email)
        
        # Pattern 2: (at) and (dot) replacements
        at_dot_pattern2 = r'\b([A-Za-z0-9._%+-]+)\s*\(at\)\s*([A-Za-z0-9.-]+)\s*\(dot\)\s*([A-Z|a-z]{2,})\b'
        matches = re.findall(at_dot_pattern2, text, re.IGNORECASE)
        for match in matches:
            email = f"{match[0]}@{match[1]}.{match[2]}".lower()
            if self._is_valid_email(email):
                emails.add(email)
        
        # Pattern 3: HTML entities &#64; for @
        entity_pattern = text.replace('&#64;', '@').replace('&#46;', '.')
        emails.update(self._extract_emails(entity_pattern))
        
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
        invalid_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.css', '.js', '.svg', '.woff', '.ttf', '.eot']
        if any(email.endswith(ext) for ext in invalid_extensions):
            return False
        
        # Skip emails with common placeholder patterns
        placeholders = ['example.com', 'test.com', 'domain.com', 'email.com', 'yoursite.com', 'yourdomain.com']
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
        
        # Skip very short domains (likely false positives)
        if len(domain) < 4:
            return False
        
        return True
    
    def close(self):
        """Close the session."""
        self.session.close()