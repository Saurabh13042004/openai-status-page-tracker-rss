"""
Event system using Publisher-Subscriber pattern for status page tracking.
"""

from typing import Callable, List, Any
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class EventType(Enum):
    """Types of events that can be published."""
    INCIDENT_DETECTED = "incident_detected"
    STATUS_UPDATE = "status_update"
    SERVICE_DEGRADED = "service_degraded"
    SERVICE_OPERATIONAL = "service_operational"


@dataclass
class StatusEvent:
    """Represents a status page event."""
    event_type: EventType
    product: str
    status: str
    timestamp: datetime
    incident_id: str = None
    details: dict = None

    def __post_init__(self):
        if self.details is None:
            self.details = {}


class EventSubscriber:
    """Handles subscription and event notification."""

    def __init__(self):
        self._subscribers: dict[EventType, List[Callable]] = {}

    def subscribe(self, event_type: EventType, handler: Callable) -> None:
        """
        Subscribe a handler to a specific event type.
        
        Args:
            event_type: The type of event to subscribe to
            handler: Callback function that will be called when event is published
        """
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: EventType, handler: Callable) -> None:
        """Unsubscribe a handler from an event type."""
        if event_type in self._subscribers:
            self._subscribers[event_type].remove(handler)

    def publish(self, event: StatusEvent) -> None:
        """
        Publish an event to all subscribers.
        
        Args:
            event: The event to publish
        """
        if event.event_type in self._subscribers:
            for handler in self._subscribers[event.event_type]:
                handler(event)


class EventDispatcher:
    """Central event dispatcher for the application."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._subscriber = EventSubscriber()
        return cls._instance

    def subscribe(self, event_type: EventType, handler: Callable) -> None:
        """Subscribe to an event type."""
        self._subscriber.subscribe(event_type, handler)

    def unsubscribe(self, event_type: EventType, handler: Callable) -> None:
        """Unsubscribe from an event type."""
        self._subscriber.unsubscribe(event_type, handler)

    def publish(self, event: StatusEvent) -> None:
        """Publish an event."""
        self._subscriber.publish(event)
