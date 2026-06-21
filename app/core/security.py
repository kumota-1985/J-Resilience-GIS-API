import socket
import urllib.parse
import ipaddress

def validate_safe_url(url: str) -> str:
    """
    Validates that a URL is safe from SSRF (Server-Side Request Forgery).
    Resolves the hostname and raises a ValueError if any resolved IP address
    falls in private, loopback, link-local, multicast, or unspecified ranges.
    
    Args:
        url: The URL to validate.
        
    Returns:
        The validated URL string if safe.
        
    Raises:
        ValueError: If the URL is invalid, uses an unsupported scheme, or resolves to an unsafe IP.
    """
    if not url:
        raise ValueError("URL cannot be empty")
        
    try:
        parsed = urllib.parse.urlparse(url)
    except Exception as e:
        raise ValueError(f"Failed to parse URL: {e}")
        
    # Enforce safe schemes
    if not parsed.scheme or parsed.scheme not in ("http", "https"):
        raise ValueError(f"Invalid scheme: {parsed.scheme or 'None'}. Only HTTP and HTTPS are allowed.")
        
    hostname = parsed.hostname
    if not hostname:
        raise ValueError("Invalid URL: missing hostname")
        
    # Resolve the hostname to all available IP addresses (both IPv4 and IPv6)
    try:
        addr_info = socket.getaddrinfo(hostname, None)
    except socket.gaierror as e:
        raise ValueError(f"Failed to resolve hostname '{hostname}': {e}")
        
    for info in addr_info:
        # The 5th element in the tuple is the sockaddr: (ip, port) or (ip, port, flowinfo, scopeid)
        ip_str = info[4][0]
        
        try:
            ip = ipaddress.ip_address(ip_str)
        except ValueError:
            # Skip invalid IP formats
            continue
            
        # Check against private, loopback, link-local, multicast, or unspecified IP ranges
        if (
            ip.is_private or 
            ip.is_loopback or 
            ip.is_link_local or 
            ip.is_multicast or 
            ip.is_unspecified
        ):
            raise ValueError(f"Unsafe URL: resolves to private/loopback IP address {ip_str}")
            
    return url
