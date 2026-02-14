"""Parse and extract data from email messages."""
from email.message import Message
from email.utils import parseaddr, parsedate_to_datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ParsedEmail:
    """Structured representation of parsed email data."""
    from_addr: str
    from_domain: str
    to_addrs: List[str]
    subject: str
    date: Optional[datetime]
    message_id: str
    body_text: str
    body_html: str
    headers: Dict[str, str]
    
    # Authentication headers
    spf_header: Optional[str]
    dkim_header: Optional[str]
    dmarc_header: Optional[str]
    auth_results: Optional[str]


class EmailParser:
    """Extracts structured data from MIME messages."""
    
    def parse(self, msg: Message) -> ParsedEmail:
        """
        Parse email message into structured data.
        
        Args:
            msg: Email Message object
            
        Returns:
            ParsedEmail with extracted data
        """
        # Extract sender
        from_name, from_addr = parseaddr(msg.get('From', ''))
        from_domain = from_addr.split('@')[-1] if '@' in from_addr else ''
        
        # Extract recipients
        to_addrs = self._extract_addresses(msg.get_all('To', []))
        
        # Extract date
        date_str = msg.get('Date')
        date = None
        if date_str:
            try:
                date = parsedate_to_datetime(date_str)
            except Exception:
                pass
        
        # Extract body
        body_text, body_html = self._extract_body(msg)
        
        # Extract all headers
        headers = {k: v for k, v in msg.items()}
        
        return ParsedEmail(
            from_addr=from_addr,
            from_domain=from_domain,
            to_addrs=to_addrs,
            subject=msg.get('Subject', ''),
            date=date,
            message_id=msg.get('Message-ID', ''),
            body_text=body_text,
            body_html=body_html,
            headers=headers,
            spf_header=msg.get('Received-SPF'),
            dkim_header=msg.get('DKIM-Signature'),
            dmarc_header=msg.get('DMARC-Filter'),
            auth_results=msg.get('Authentication-Results')
        )
    
    def _extract_addresses(self, addr_list: List[str]) -> List[str]:
        """Extract email addresses from header values."""
        addresses = []
        for addr_str in addr_list:
            if addr_str:
                for name, addr in [parseaddr(a.strip()) for a in addr_str.split(',')]:
                    if addr:
                        addresses.append(addr)
        return addresses
    
    def _extract_body(self, msg: Message) -> Tuple[str, str]:
        """
        Extract text and HTML body from message.
        
        Returns:
            Tuple of (text_body, html_body)
        """
        text_body = ""
        html_body = ""
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                disposition = part.get('Content-Disposition', '')
                
                # Skip attachments
                if 'attachment' in disposition:
                    continue
                
                if content_type == 'text/plain':
                    try:
                        text_body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    except Exception:
                        pass
                elif content_type == 'text/html':
                    try:
                        html_body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    except Exception:
                        pass
        else:
            # Non-multipart message
            content_type = msg.get_content_type()
            try:
                body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                if content_type == 'text/plain':
                    text_body = body
                elif content_type == 'text/html':
                    html_body = body
            except Exception:
                pass
        
        return text_body, html_body