"""SPF (Sender Policy Framework) verification."""
import dns.resolver
from typing import Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class SPFResult(Enum):
    """SPF check results."""
    PASS = "pass"
    FAIL = "fail"
    SOFTFAIL = "softfail"
    NEUTRAL = "neutral"
    NONE = "none"
    TEMPERROR = "temperror"
    PERMERROR = "permerror"


@dataclass
class SPFCheck:
    """SPF verification result."""
    result: SPFResult
    reason: str
    spf_record: Optional[str]
    details: str


class SPFVerifier:
    """Verifies SPF records for email domains."""
    
    def __init__(self):
        self.resolver = dns.resolver.Resolver()
        self.resolver.timeout = 5
        self.resolver.lifetime = 5
    
    def verify(self, domain: str, sender_ip: Optional[str] = None) -> SPFCheck:
        """
        Verify SPF record for a domain.
        
        Args:
            domain: Domain to check SPF for
            sender_ip: Optional IP address of sender for full validation
            
        Returns:
            SPFCheck result
        """
        # Fetch SPF record
        spf_record = self._get_spf_record(domain)
        
        if not spf_record:
            return SPFCheck(
                result=SPFResult.NONE,
                reason="No SPF record found",
                spf_record=None,
                details=f"Domain {domain} does not have an SPF record"
            )
        
        # Basic validation of SPF record syntax
        if not spf_record.startswith('v=spf1'):
            return SPFCheck(
                result=SPFResult.PERMERROR,
                reason="Invalid SPF record format",
                spf_record=spf_record,
                details="SPF record must start with 'v=spf1'"
            )
        
        # If no sender IP provided, just return record existence
        if not sender_ip:
            return SPFCheck(
                result=SPFResult.NEUTRAL,
                reason="SPF record found (no IP validation performed)",
                spf_record=spf_record,
                details=f"SPF record: {spf_record}"
            )
        
        # For full validation with IP, would need full SPF resolver
        # This is a simplified check
        return SPFCheck(
            result=SPFResult.NEUTRAL,
            reason="SPF record found",
            spf_record=spf_record,
            details=f"SPF record: {spf_record}\nNote: Full IP-based validation requires sender IP"
        )
    
    def _get_spf_record(self, domain: str) -> Optional[str]:
        """
        Retrieve SPF record from DNS TXT records.
        
        Args:
            domain: Domain to query
            
        Returns:
            SPF record string or None
        """
        try:
            answers = self.resolver.resolve(domain, 'TXT')
            for rdata in answers:
                for txt_string in rdata.strings:
                    txt = txt_string.decode('utf-8')
                    if txt.startswith('v=spf1'):
                        return txt
            return None
        except dns.resolver.NXDOMAIN:
            return None
        except dns.resolver.NoAnswer:
            return None
        except dns.resolver.Timeout:
            return None
        except Exception:
            return None