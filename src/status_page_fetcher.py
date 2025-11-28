"""
Fetches and parses data from OpenAI Status Page API.
OpenAI uses Atlassian's Statuspage.io platform for their status page.
"""

import requests
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass


OPENAI_STATUS_PAGE_API = "https://status.openai.com/api/v2"
OPENAI_COMPONENTS_ENDPOINT = f"{OPENAI_STATUS_PAGE_API}/components.json"
OPENAI_INCIDENTS_ENDPOINT = f"{OPENAI_STATUS_PAGE_API}/incidents.json"


@dataclass
class Component:
    """Represents a service component (product)."""
    id: str
    name: str
    status: str
    description: str = None
    updated_at: Optional[datetime] = None


@dataclass
class Incident:
    """Represents an incident or update."""
    id: str
    name: str
    status: str
    created_at: datetime
    updated_at: datetime
    impact: str
    body: str
    components: List[Component]


class OpenAIStatusPageFetcher:
    """Fetches data from OpenAI Status Page API."""

    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session = requests.Session()

    def fetch_components(self) -> List[Component]:
        """
        Fetch all service components from OpenAI Status Page.
        
        Returns:
            List of Component objects representing OpenAI services
        """
        try:
            response = self.session.get(OPENAI_COMPONENTS_ENDPOINT, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()

            components = []
            for comp in data.get("components", []):
                updated_at = None
                if comp.get("updated_at"):
                    updated_at = datetime.fromisoformat(comp["updated_at"].replace("Z", "+00:00"))

                component = Component(
                    id=comp["id"],
                    name=comp["name"],
                    status=comp["status"],
                    description=comp.get("description"),
                    updated_at=updated_at,
                )
                components.append(component)

            return components
        except requests.RequestException as e:
            print(f"Error fetching components: {e}")
            return []

    def fetch_incidents(self, limit: int = 50) -> List[Incident]:
        """
        Fetch incidents and updates from OpenAI Status Page.
        
        Args:
            limit: Maximum number of incidents to fetch
            
        Returns:
            List of Incident objects
        """
        try:
            params = {"limit": limit}
            response = self.session.get(OPENAI_INCIDENTS_ENDPOINT, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()

            incidents = []
            for inc in data.get("incidents", []):
                # Parse timestamps
                created_at = datetime.fromisoformat(inc["created_at"].replace("Z", "+00:00"))
                updated_at = datetime.fromisoformat(inc["updated_at"].replace("Z", "+00:00"))

                # Extract affected components
                components = []
                for comp in inc.get("components", []):
                    component = Component(
                        id=comp["id"],
                        name=comp["name"],
                        status=comp["status"],
                    )
                    components.append(component)

                incident = Incident(
                    id=inc["id"],
                    name=inc["name"],
                    status=inc["status"],
                    created_at=created_at,
                    updated_at=updated_at,
                    impact=inc["impact"],
                    body=inc["body"],
                    components=components,
                )
                incidents.append(incident)

            return incidents
        except requests.RequestException as e:
            print(f"Error fetching incidents: {e}")
            return []

    def get_all_status(self) -> Dict[str, str]:
        """
        Get current status of all OpenAI components.
        
        Returns:
            Dictionary mapping component name to status
        """
        components = self.fetch_components()
        return {comp.name: comp.status for comp in components}

    def close(self):
        """Close the session."""
        self.session.close()
