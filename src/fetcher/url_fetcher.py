"""Fetch email content from URLs."""
import requests
from email import message_from_bytes
from typing import Optional
from email.message import Message


class URLFetcher:
    """Handles fetching email content from URLs."""
    
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'EmailVerifier/1.0'
        })
    
    def fetch(self, url: str) -> Message:
        """
        Fetch email from URL and parse as MIME message.
        
        Args:
            url: URL to fetch the email from
            
        Returns:
            Parsed email Message object
            
        Raises:
            requests.RequestException: If fetch fails
            ValueError: If content is not valid email format
        """
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        
        # Parse as email message
        try:
            msg = message_from_bytes(response.content)
            return msg
        except Exception as e:
            raise ValueError(f"Invalid email format: {e}")
    
    def close(self):
        """Close the session."""
        self.session.close()