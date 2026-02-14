"""DKIM (DomainKeys Identified Mail) verification."""
import dkim
from email.message import Message
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class DKIMResult(Enum):
    """DKIM verification results."""
    PASS = "pass"
    FAIL = "fail"
    NONE = "none"
    TEMPERROR = "temperror"
    PERMERROR = "permerror"


@dataclass
class DKIMCheck:
    """DKIM verification result."""
    result: DKIMResult
    reason: str
    signature_found: bool
    domain: Optional[str]
    selector: Optional[str]
    details: str


class DKIMVerifier:
    """Verifies DKIM signatures in email messages."""
    
    def verify(self, msg: Message, raw_email: bytes) -> DKIMCheck:
        """
        Verify DKIM signature in email.
        
        Args:
            msg: Parsed email Message object
            raw_email: Raw email bytes (needed for DKIM verification)
            
        Returns:
            DKIMCheck result
        """
        # Check if DKIM-Signature header exists
        dkim_header = msg.get('DKIM-Signature')
        
        if not dkim_header:
            return DKIMCheck(
                result=DKIMResult.NONE,
                reason="No DKIM signature found",
                signature_found=False,
                domain=None,
                selector=None,
                details="Email does not contain a DKIM-Signature header"
            )
        
        # Extract domain and selector from DKIM header
        domain = self._extract_dkim_tag(dkim_header, 'd')
        selector = self._extract_dkim_tag(dkim_header, 's')
        
        # Perform DKIM verification
        try:
            result = dkim.verify(raw_email)
            
            if result:
                return DKIMCheck(
                    result=DKIMResult.PASS,
                    reason="DKIM signature valid",
                    signature_found=True,
                    domain=domain,
                    selector=selector,
                    details=f"DKIM signature verified successfully\nDomain: {domain}\nSelector: {selector}"
                )
            else:
                return DKIMCheck(
                    result=DKIMResult.FAIL,
                    reason="DKIM signature invalid",
                    signature_found=True,
                    domain=domain,
                    selector=selector,
                    details=f"DKIM signature verification failed\nDomain: {domain}\nSelector: {selector}"
                )
        except dkim.DKIMException as e:
            return DKIMCheck(
                result=DKIMResult.PERMERROR,
                reason=f"DKIM verification error: {str(e)}",
                signature_found=True,
                domain=domain,
                selector=selector,
                details=f"Error during DKIM verification: {str(e)}"
            )
        except Exception as e:
            return DKIMCheck(
                result=DKIMResult.TEMPERROR,
                reason=f"Unexpected error: {str(e)}",
                signature_found=True,
                domain=domain,
                selector=selector,
                details=f"Unexpected error during verification: {str(e)}"
            )
    
    def _extract_dkim_tag(self, dkim_header: str, tag: str) -> Optional[str]:
        """
        Extract a tag value from DKIM-Signature header.
        
        Args:
            dkim_header: DKIM-Signature header value
            tag: Tag to extract (e.g., 'd', 's', 'a')
            
        Returns:
            Tag value or None
        """
        try:
            # Remove whitespace and newlines
            header = dkim_header.replace('\n', '').replace('\r', '').replace(' ', '')
            
            # Split by semicolon
            parts = header.split(';')
            
            for part in parts:
                if '=' in part:
                    key, value = part.split('=', 1)
                    if key.strip() == tag:
                        return value.strip()
            return None
        except Exception:
            return None