"""Client services for search and details.

WP-07A: Client Search & Details
"""
from .search import search_clients
from .details import get_client_details

__all__ = ['search_clients', 'get_client_details']
