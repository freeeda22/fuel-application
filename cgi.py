# Temporary shim to satisfy "import cgi" for Django on Python >=3.13.
# NOT a full replacement — install Python 3.11 and remove this file when possible.

from io import BytesIO

def parse_header(value):
    """
    Minimal parse_header: returns (main, params).
    Handles str or bytes input; params values are bytes when input was bytes.
    """
    if value is None:
        return ("", {})
    is_bytes = isinstance(value, (bytes, bytearray))
    s = value.decode("ascii", "ignore") if is_bytes else str(value)
    parts = [p.strip() for p in s.split(";") if p.strip()]
    main = parts[0] if parts else ""
    params = {}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            v = v.strip().strip('"')
            params[k.lower()] = v.encode("ascii") if is_bytes else v
    return (main.encode("ascii") if is_bytes else main, params)

class FieldStorage:
    """Very small placeholder so Django can import FieldStorage. Not a parser."""
    def __init__(self, *args, **kwargs):
        self.name = None
        self.filename = None
        self.file = BytesIO()
        self.value = b""

def escape(s):
    return s