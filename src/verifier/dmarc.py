"""DMARC (Domain-based Message Authentication, Reporting & Conformance) verification."""
import dns.resolver
from typing import Optional, Dict
from dataclasses import dataclass
from enum import Enum


class DMARCPolicy(Enum):
    """DMARC policy actions."""
    NONE = "none"
    QUARANTINE = "quarantine"
    REJECT = "reject"


class DMARCResult(Enum):
    """DMARC check results."""
    PASS = "pass"
    FAIL = "fail"
    NONE = "none"
    TEMPERROR = "temperror"
    PERMERROR = "permerror"


@dataclass
class DMARCCheck:
    """DMARC verification result."""
    result: DMARCResult
    reason: str
    dmarc_record: Optional[str]
    policy: Optional[DMARCPolicy]
    subdomain_policy: Optional[DMARCPolicy]
    percentage: Optional[int]
    details: str


class DMARCVerifier:
    """Verifies DMARC policies for email domains."""
    
    def __init__(self):
        self.resolver = dns.resolver.Resolver()
        self.resolver.timeout = 5
        self.resolver.lifetime = 5
    
    def verify(self, domain: str) -> DMARCCheck:
        """
        Verify DMARC record for a domain.
        
        Args:
            domain: Domain to check DMARC for
            
        Returns:
            DMARCCheck result
        """
        # Fetch DMARC record (always at _dmarc subdomain)
        dmarc_domain = f"_dmarc.{domain}"
        dmarc_record = self._get_dmarc_record(dmarc_domain)
        
        if not dmarc_record:
            return DMARCCheck(
                result=DMARCResult.NONE,
                reason="No DMARC record found",
                dmarc_record=None,
                policy=None,
                subdomain_policy=None,
                percentage=None,
                details=f"Domain {domain} does not have a DMARC record at {dmarc_domain}"
            )
        
        # Parse DMARC record
        parsed = self._parse_dmarc_record(dmarc_record)
        
        if not parsed:
            return DMARCCheck(
                result=DMARCResult.PERMERROR,
                reason="Invalid DMARC record format",
                dmarc_record=dmarc_record,
                policy=None,
                subdomain_policy=None,
                percentage=None,
                details=f"DMARC record found but could not be parsed: {dmarc_record}"
            )
        
        policy = parsed.get('p')
        subdomain_policy = parsed.get('sp', policy)  # Default to main policy
        percentage = parsed.get('pct', 100)
        
        return DMARCCheck(
            result=DMARCResult.PASS,
            reason="DMARC record found and valid",
            dmarc_record=dmarc_record,
            policy=DMARCPolicy(policy) if policy else None,
            subdomain_policy=DMARCPolicy(subdomain_policy) if subdomain_policy else None,
            percentage=percentage,
            details=self._format_details(parsed, dmarc_record)
        )
    
    def _get_dmarc_record(self, dmarc_domain: str) -> Optional[str]:
        """
        Retrieve DMARC record from DNS TXT records.
        
        Args:
            dmarc_domain: _dmarc.domain to query
            
        Returns:
            DMARC record string or None
        """
        try:
            answers = self.resolver.resolve(dmarc_domain, 'TXT')
            for rdata in answers:
                for txt_string in rdata.strings:
                    txt = txt_string.decode('utf-8')
                    if txt.startswith('v=DMARC1'):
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
    
    def _parse_dmarc_record(self, record: str) -> Optional[Dict[str, any]]:
        """
        Parse DMARC record into key-value pairs.
        
        Args:
            record: DMARC record string
            
        Returns:
            Dictionary of DMARC tags or None if invalid
        """
        try:
            if not record.startswith('v=DMARC1'):
                return None
            
            parsed = {}
            # Remove spaces and split by semicolon
            parts = record.replace(' ', '').split(';')
            
            for part in parts:
                if '=' in part:
                    key, value = part.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    # Convert percentage to int
                    if key == 'pct':
                        try:
                            parsed[key] = int(value)
                        except ValueError:
                            parsed[key] = 100
                    else:
                        parsed[key] = value
            
            return parsed
        except Exception:
            return None
    
    def _format_details(self, parsed: Dict[str, any], record: str) -> str:
        """Format DMARC details for display."""
        details = [f"DMARC Record: {record}\n"]
        
        if 'p' in parsed:
            details.append(f"Policy: {parsed['p']}")
        if 'sp' in parsed:
            details.append(f"Subdomain Policy: {parsed['sp']}")
        if 'pct' in parsed:
            details.append(f"Percentage: {parsed['pct']}%")
        if 'rua' in parsed:
            details.append(f"Aggregate Reports: {parsed['rua']}")
        if 'ruf' in parsed:
            details.append(f"Forensic Reports: {parsed['ruf']}")
        if 'adkim' in parsed:
            details.append(f"DKIM Alignment: {parsed['adkim']}")
        if 'aspf' in parsed:
            details.append(f"SPF Alignment: {parsed['aspf']}")
        
        return '\n'.join(details)