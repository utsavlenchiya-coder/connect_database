"""
Security Utilities

Provides functions for masking sensitive data and sanitizing inputs.
"""

from typing import Dict, Any


def mask_sensitive_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Mask sensitive data in a dictionary.
    
    Args:
        data (Dict[str, Any]): Dictionary potentially containing sensitive data.
    
    Returns:
        Dict[str, Any]: Dictionary with masked sensitive fields.
    """
    masked_data = data.copy()
    
    sensitive_fields = ['password', 'secret', 'token', 'api_key', 'private_key']
    
    for key in masked_data.keys():
        if any(field in key.lower() for field in sensitive_fields):
            if masked_data[key]:
                masked_data[key] = '****'
    
    return masked_data

