"""
Change detection system to identify new incidents and status changes.
"""

from typing import Dict, List, Tuple, Set
from datetime import datetime
from src.status_page_fetcher import Component, Incident
import json


class ChangeDetector:
    """
    Detects changes in service status and incidents.
    Maintains state to compare against new data.
    """

    def __init__(self):
        # Store last known state of components: {component_name: status}
        self._component_states: Dict[str, str] = {}
        
        # Store seen incidents: {incident_id: incident_updated_at}
        self._seen_incidents: Dict[str, str] = {}
        
        # Store last seen incident bodies to detect updates
        self._incident_bodies: Dict[str, str] = {}

    def detect_component_changes(self, components: List[Component]) -> List[Tuple[Component, str, str]]:
        """
        Detect status changes in components.
        
        Args:
            components: Current list of components
            
        Returns:
            List of (component, old_status, new_status) tuples for changed components
        """
        changes = []
        
        for comp in components:
            old_status = self._component_states.get(comp.name)
            if old_status is not None and old_status != comp.status:
                changes.append((comp, old_status, comp.status))
            
            # Update state
            self._component_states[comp.name] = comp.status

        return changes

    def detect_new_incidents(self, incidents: List[Incident]) -> List[Incident]:
        """
        Detect new or updated incidents.
        
        Args:
            incidents: Current list of incidents
            
        Returns:
            List of new or recently updated incidents
        """
        new_incidents = []

        for incident in incidents:
            # Check if incident is new
            if incident.id not in self._seen_incidents:
                new_incidents.append(incident)
                self._seen_incidents[incident.id] = incident.updated_at.isoformat()
                self._incident_bodies[incident.id] = incident.body
            else:
                # Check if incident has been updated
                last_known_update = self._seen_incidents[incident.id]
                current_update = incident.updated_at.isoformat()
                
                if current_update != last_known_update:
                    new_incidents.append(incident)
                    self._seen_incidents[incident.id] = current_update
                    self._incident_bodies[incident.id] = incident.body

        return new_incidents

    def detect_component_status_by_incidents(self, incidents: List[Incident]) -> List[Tuple[str, str]]:
        """
        Extract component status information from incidents.
        This helps identify affected services from incidents.
        
        Args:
            incidents: List of incidents to analyze
            
        Returns:
            List of (component_name, status) tuples from incidents
        """
        affected_services = []
        
        for incident in incidents:
            if incident.status not in ["resolved"]:  # Only unresolved incidents
                for component in incident.components:
                    affected_services.append((component.name, incident.status))

        return affected_services

    def reset(self):
        """Reset the change detector state."""
        self._component_states.clear()
        self._seen_incidents.clear()
        self._incident_bodies.clear()
