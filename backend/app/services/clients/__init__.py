"""Client services for search, details, and NS tracking.

WP-07A: Client Search & Details
WP-07C: NS Summary and Details
"""
from .search import search_clients
from .details import get_client_details
from .ns import get_ns_summary, get_client_ns_details

__all__ = ['search_clients', 'get_client_details', 'get_ns_summary', 'get_client_ns_details']
