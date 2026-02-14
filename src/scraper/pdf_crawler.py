"""Crawl websites to find and download PDFs for email extraction."""
import requests
import time
import os
import tempfile
from typing import List, Set, Tuple
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from dataclasses import dataclass


@dataclass
class PDFLink:
    """Information about a found PDF."""
    url: str
    filename: str
    source_page: str


class PDFCrawler:
    """Crawls websites to find and download PDF files."""
    
    def __init__(self, delay: float = 2.0, timeout: int = 30, max_depth: int = 1):
        """
        Initialize PDF crawler.
        
        Args:
            delay: Delay between requests in seconds
            timeout: Request timeout in seconds
            max_depth: Maximum crawl depth (1 = only initial page, 2 = follow links once, etc.)
        """
        self.delay = delay
        self.timeout = timeout
        self.max_depth = max_depth
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
        })
        self.visited_urls: Set[str] = set()
    
    def find_pdfs(self, start_url: str) -> List[PDFLink]:
        """
        Find all PDF links on a website.
        
        Args:
            start_url: Starting URL to crawl from
            
        Returns:
            List of PDFLink objects found
        """
        pdf_links = []
        self._crawl_for_pdfs(start_url, pdf_links, depth=0)
        return pdf_links
    
    def _crawl_for_pdfs(self, url: str, pdf_links: List[PDFLink], depth: int):
        """
        Recursively crawl pages to find PDFs.
        
        Args:
            url: Current URL to crawl
            pdf_links: List to accumulate found PDFs
            depth: Current crawl depth
        """
        # Stop if max depth reached
        if depth > self.max_depth:
            return
        
        # Skip if already visited
        if url in self.visited_urls:
            return
        
        self.visited_urls.add(url)
        
        # Add delay
        time.sleep(self.delay)
        
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all links
            for link in soup.find_all('a', href=True):
                href = link['href']
                absolute_url = urljoin(url, href)
                
                # Check if it's a PDF
                if self._is_pdf_link(absolute_url):
                    # Extract filename from URL
                    filename = os.path.basename(urlparse(absolute_url).path)
                    if not filename:
                        filename = "document.pdf"
                    
                    # Add to list if not already there
                    if not any(pdf.url == absolute_url for pdf in pdf_links):
                        pdf_links.append(PDFLink(
                            url=absolute_url,
                            filename=filename,
                            source_page=url
                        ))
                
                # Recursively crawl HTML pages (if not max depth)
                elif depth < self.max_depth and self._is_same_domain(url, absolute_url):
                    if self._is_html_link(absolute_url):
                        self._crawl_for_pdfs(absolute_url, pdf_links, depth + 1)
        
        except Exception:
            # Skip pages that fail to load
            pass
    
    def _is_pdf_link(self, url: str) -> bool:
        """Check if URL points to a PDF file."""
        parsed = urlparse(url)
        path = parsed.path.lower()
        return path.endswith('.pdf') or 'pdf' in parsed.query.lower()
    
    def _is_html_link(self, url: str) -> bool:
        """Check if URL likely points to an HTML page."""
        parsed = urlparse(url)
        path = parsed.path.lower()
        
        # Skip common non-HTML extensions
        skip_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.css', '.js', '.xml', 
                          '.zip', '.tar', '.gz', '.doc', '.docx', '.xls', '.xlsx']
        
        for ext in skip_extensions:
            if path.endswith(ext):
                return False
        
        return True
    
    def _is_same_domain(self, base_url: str, check_url: str) -> bool:
        """Check if two URLs are on the same domain."""
        base_domain = urlparse(base_url).netloc
        check_domain = urlparse(check_url).netloc
        return base_domain == check_domain
    
    def download_pdf(self, pdf_link: PDFLink, output_dir: str = None) -> str:
        """
        Download a PDF file.
        
        Args:
            pdf_link: PDFLink object to download
            output_dir: Directory to save PDF (uses temp dir if None)
            
        Returns:
            Path to downloaded PDF file
        """
        # Add delay before download
        time.sleep(self.delay)
        
        # Determine output path
        if output_dir is None:
            output_dir = tempfile.gettempdir()
        
        output_path = os.path.join(output_dir, pdf_link.filename)
        
        # Download PDF
        response = self.session.get(pdf_link.url, timeout=self.timeout)
        response.raise_for_status()
        
        # Save to file
        with open(output_path, 'wb') as f:
            f.write(response.content)
        
        return output_path
    
    def download_all_pdfs(self, pdf_links: List[PDFLink], output_dir: str = None) -> List[Tuple[PDFLink, str]]:
        """
        Download all PDFs from a list.
        
        Args:
            pdf_links: List of PDFLink objects
            output_dir: Directory to save PDFs
            
        Returns:
            List of tuples (PDFLink, local_filepath)
        """
        downloaded = []
        
        for pdf_link in pdf_links:
            try:
                filepath = self.download_pdf(pdf_link, output_dir)
                downloaded.append((pdf_link, filepath))
            except Exception:
                # Skip PDFs that fail to download
                pass
        
        return downloaded
    
    def close(self):
        """Close the session."""
        self.session.close()