"""Verify email addresses via SMTP connection."""
import smtplib
import dns.resolver
import socket
from typing import Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class EmailStatus(Enum):
    """Email verification status."""
    VALID = "valid"
    INVALID = "invalid"
    UNKNOWN = "unknown"
    ERROR = "error"


@dataclass
class VerificationResult:
    """Email verification result."""
    email: str
    status: EmailStatus
    reason: str
    mx_records: list
    details: str


class EmailVerifier:
    """Verifies email addresses via SMTP."""
    
    def __init__(self, timeout: int = 10, from_email: str = "verify@example.com"):
        self.timeout = timeout
        self.from_email = from_email
        self.resolver = dns.resolver.Resolver()
        self.resolver.timeout = 5
        self.resolver.lifetime = 5
    
    def verify(self, email: str) -> VerificationResult:
        """
        Verify if an email address exists.
        
        Args:
            email: Email address to verify
            
        Returns:
            VerificationResult with verification status
        """
        # Basic format validation
        if not self._is_valid_format(email):
            return VerificationResult(
                email=email,
                status=EmailStatus.INVALID,
                reason="Invalid email format",
                mx_records=[],
                details="Email address format is invalid"
            )
        
        # Extract domain
        try:
            local, domain = email.split('@')
        except ValueError:
            return VerificationResult(
                email=email,
                status=EmailStatus.INVALID,
                reason="Invalid email format",
                mx_records=[],
                details="Could not parse email address"
            )
        
        # Get MX records
        mx_records = self._get_mx_records(domain)
        
        if not mx_records:
            return VerificationResult(
                email=email,
                status=EmailStatus.INVALID,
                reason="No MX records found",
                mx_records=[],
                details=f"Domain {domain} has no mail servers configured"
            )
        
        # Try SMTP verification with each MX record
        status, reason, details = self._verify_smtp(email, mx_records)
        
        return VerificationResult(
            email=email,
            status=status,
            reason=reason,
            mx_records=[mx[1] for mx in mx_records],
            details=details
        )
    
    def _is_valid_format(self, email: str) -> bool:
        """
        Check if email has valid format.
        
        Args:
            email: Email address
            
        Returns:
            True if format is valid
        """
        if '@' not in email:
            return False
        
        parts = email.split('@')
        if len(parts) != 2:
            return False
        
        local, domain = parts
        
        if not local or not domain:
            return False
        
        if '.' not in domain:
            return False
        
        return True
    
    def _get_mx_records(self, domain: str) -> list:
        """
        Get MX records for domain.
        
        Args:
            domain: Domain to query
            
        Returns:
            List of (priority, hostname) tuples sorted by priority
        """
        try:
            answers = self.resolver.resolve(domain, 'MX')
            mx_records = []
            
            for rdata in answers:
                mx_records.append((
                    rdata.preference,
                    str(rdata.exchange).rstrip('.')
                ))
            
            # Sort by priority (lower is higher priority)
            mx_records.sort(key=lambda x: x[0])
            return mx_records
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.Timeout):
            return []
        except Exception:
            return []
    
    def _verify_smtp(self, email: str, mx_records: list) -> Tuple[EmailStatus, str, str]:
        """
        Verify email via SMTP connection.
        
        Args:
            email: Email address to verify
            mx_records: List of (priority, hostname) tuples
            
        Returns:
            Tuple of (status, reason, details)
        """
        # Try each MX record in priority order
        for priority, mx_host in mx_records:
            try:
                # Connect to mail server
                server = smtplib.SMTP(timeout=self.timeout)
                server.set_debuglevel(0)
                
                # Connect
                code, message = server.connect(mx_host)
                if code != 220:
                    continue
                
                # Say EHLO
                server.ehlo()
                
                # MAIL FROM
                code, message = server.mail(self.from_email)
                if code != 250:
                    server.quit()
                    continue
                
                # RCPT TO
                code, message = server.rcpt(email)
                server.quit()
                
                # Interpret response
                if code == 250:
                    return (
                        EmailStatus.VALID,
                        "Email exists",
                        f"SMTP verification successful via {mx_host}\nResponse code: {code}"
                    )
                elif code >= 500:
                    return (
                        EmailStatus.INVALID,
                        "Email does not exist",
                        f"Mail server rejected address via {mx_host}\nResponse code: {code}\nMessage: {message.decode('utf-8', errors='ignore')}"
                    )
                else:
                    # Temporary error, try next MX
                    continue
                
            except smtplib.SMTPServerDisconnected:
                continue
            except smtplib.SMTPConnectError:
                continue
            except socket.timeout:
                continue
            except socket.error:
                continue
            except Exception as e:
                continue
        
        # Could not verify with any MX server
        return (
            EmailStatus.UNKNOWN,
            "Could not verify",
            "Unable to establish SMTP connection to mail servers. This doesn't necessarily mean the email is invalid - the server may be blocking verification attempts."
        )