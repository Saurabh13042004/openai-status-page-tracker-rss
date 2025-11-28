"""
Event handlers that subscribe to status events and perform actions.
"""

from datetime import datetime
from src.events import StatusEvent, EventType
from typing import Optional


class ConsoleLogger:
    """Logs status events to console with formatted output."""

    @staticmethod
    def on_incident_detected(event: StatusEvent) -> None:
        """Handle incident detection events."""
        timestamp = event.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n[{timestamp}] 🚨 INCIDENT DETECTED")
        print(f"  Product: {event.product}")
        print(f"  Status: {event.status}")
        if event.incident_id:
            print(f"  Incident ID: {event.incident_id}")
        if event.details:
            for key, value in event.details.items():
                if key not in ["product", "status"]:
                    print(f"  {key.replace('_', ' ').title()}: {value}")

    @staticmethod
    def on_status_update(event: StatusEvent) -> None:
        """Handle status update events."""
        timestamp = event.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n[{timestamp}] 📊 STATUS UPDATE")
        print(f"  Product: {event.product}")
        print(f"  Status: {event.status}")
        if event.details:
            for key, value in event.details.items():
                if key not in ["product", "status"]:
                    print(f"  {key.replace('_', ' ').title()}: {value}")

    @staticmethod
    def on_service_degraded(event: StatusEvent) -> None:
        """Handle service degradation events."""
        timestamp = event.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n[{timestamp}] ⚠️  SERVICE DEGRADED")
        print(f"  Product: {event.product}")
        print(f"  Status: {event.status}")
        if event.details:
            for key, value in event.details.items():
                if key not in ["product", "status"]:
                    print(f"  {key.replace('_', ' ').title()}: {value}")

    @staticmethod
    def on_service_operational(event: StatusEvent) -> None:
        """Handle service operational events."""
        timestamp = event.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n[{timestamp}] ✅ SERVICE OPERATIONAL")
        print(f"  Product: {event.product}")
        print(f"  Status: {event.status}")


class FileLogger:
    """Logs events to a file for persistence."""

    def __init__(self, filepath: str = "status_events.log"):
        self.filepath = filepath

    def on_any_event(self, event: StatusEvent) -> None:
        """Log any event to file."""
        timestamp = event.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(self.filepath, "a") as f:
                f.write(f"[{timestamp}] {event.event_type.value}: ")
                f.write(f"Product={event.product}, Status={event.status}")
                if event.incident_id:
                    f.write(f", Incident={event.incident_id}")
                f.write("\n")
        except IOError as e:
            print(f"Error writing to log file: {e}")


class MetricsCollector:
    """Collects metrics about events (optional for monitoring)."""

    def __init__(self):
        self.event_counts = {}
        self.events_by_product = {}

    def on_any_event(self, event: StatusEvent) -> None:
        """Track event metrics."""
        # Count by event type
        event_key = event.event_type.value
        self.event_counts[event_key] = self.event_counts.get(event_key, 0) + 1

        # Count by product
        self.events_by_product[event.product] = self.events_by_product.get(event.product, 0) + 1

    def get_summary(self) -> str:
        """Return a summary of collected metrics."""
        summary = "\n📈 Event Metrics:\n"
        summary += "  Events by Type:\n"
        for event_type, count in self.event_counts.items():
            summary += f"    - {event_type}: {count}\n"
        summary += "  Events by Product:\n"
        for product, count in self.events_by_product.items():
            summary += f"    - {product}: {count}\n"
        return summary
