"""DNS validation checks for email domains."""
import dns.resolver
from typing import List, Optional
from dataclasses import dataclass


@dataclass
class MXRecord:
    """MX record data."""
    priority: int
    hostname: str


@dataclass
class DNSCheck:
    """DNS validation result."""
    domain: str
    mx_records: List[MXRecord]
    has_mx: bool
    has_a_record: bool
    details: str


class DNSValidator:
    """Validates DNS records for email domains."""
    
    def __init__(self):
        self.resolver = dns.resolver.Resolver()
        self.resolver.timeout = 5
        self.resolver.lifetime = 5
    
    def validate_domain(self, domain: str) -> DNSCheck:
        """
        Validate DNS records for email domain.
        
        Args:
            domain: Domain to validate
            
        Returns:
            DNSCheck result
        """
        mx_records = self._get_mx_records(domain)
        has_a = self._has_a_record(domain)
        
        details = self._format_details(domain, mx_records, has_a)
        
        return DNSCheck(
            domain=domain,
            mx_records=mx_records,
            has_mx=len(mx_records) > 0,
            has_a_record=has_a,
            details=details
        )
    
    def _get_mx_records(self, domain: str) -> List[MXRecord]:
        """
        Retrieve MX records for domain.
        
        Args:
            domain: Domain to query
            
        Returns:
            List of MXRecord objects
        """
        try:
            answers = self.resolver.resolve(domain, 'MX')
            mx_records = []
            
            for rdata in answers:
                mx_records.append(MXRecord(
                    priority=rdata.preference,
                    hostname=str(rdata.exchange).rstrip('.')
                ))
            
            # Sort by priority (lower is higher priority)
            mx_records.sort(key=lambda x: x.priority)
            return mx_records
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.Timeout):
            return []
        except Exception:
            return []
    
    def _has_a_record(self, domain: str) -> bool:
        """
        Check if domain has A record (IPv4).
        
        Args:
            domain: Domain to query
            
        Returns:
            True if A record exists
        """
        try:
            self.resolver.resolve(domain, 'A')
            return True
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.Timeout):
            return False
        except Exception:
            return False
    
    def _format_details(self, domain: str, mx_records: List[MXRecord], has_a: bool) -> str:
        """Format DNS check details for display."""
        details = [f"Domain: {domain}\n"]
        
        if mx_records:
            details.append("MX Records:")
            for mx in mx_records:
                details.append(f"  Priority {mx.priority}: {mx.hostname}")
        else:
            details.append("MX Records: None found")
        
        details.append(f"\nA Record: {'Found' if has_a else 'Not found'}")
        
        if not mx_records and not has_a:
            details.append("\n⚠️  Domain has no MX or A records - cannot receive email")
        elif not mx_records:
            details.append("\n⚠️  No MX records - email may be delivered to A record")
        
        return '\n'.join(details)