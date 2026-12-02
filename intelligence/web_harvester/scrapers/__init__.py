"""Web Harvester Scrapers"""

from .github import GitHubScraper
from .docker_hub import DockerHubScraper
from .generic import GenericScraper

__all__ = ['GitHubScraper', 'DockerHubScraper', 'GenericScraper']