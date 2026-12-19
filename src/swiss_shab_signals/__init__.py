"""Swiss company trigger events from the public SHAB / Amtsblattportal API."""
from .client import ShabClient, ShabError, Signal
from .filters import legal_entity_name

__all__ = ["ShabClient", "ShabError", "Signal", "legal_entity_name"]
__version__ = "0.1.0"
