"""
Privacy and Anonymization Services
Implements data masking for different access levels
"""
import hashlib


def hash_vin(vin: str) -> str:
    """
    Hash VIN for auditor-level access.
    Uses SHA-256, returns first 8 characters prefixed with 'ANON_'
    """
    if not vin or vin == 'UNKNOWN':
        return 'ANON_UNKNOWN'
    
    hashed = hashlib.sha256(vin.encode()).hexdigest()[:8].upper()
    return f'ANON_{hashed}'


def anonymize_gps(coordinate: float, precision: int = 2) -> float:
    """
    Anonymize GPS coordinates by reducing precision.
    Default: Round to 2 decimal places (~1.1km accuracy)
    """
    if coordinate is None:
        return None
    return round(coordinate, precision)


def mask_sensitive_data(data: dict, fields_to_mask: list) -> dict:
    """
    Generic function to mask sensitive fields in a dictionary.
    Replaces values with asterisks.
    """
    masked = data.copy()
    for field in fields_to_mask:
        if field in masked:
            value = str(masked[field])
            if len(value) > 4:
                masked[field] = value[:2] + '*' * (len(value) - 4) + value[-2:]
            else:
                masked[field] = '*' * len(value)
    return masked
