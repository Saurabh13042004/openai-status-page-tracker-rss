#!/usr/bin/env python3
"""
OpenAI Status Page Monitor
Efficiently tracks service status updates using RSS feed monitoring.
Scalable to 100+ status pages with minimal resource usage.

Architecture:
- Uses RSS/Atom feeds (industry standard for status pages)
- Efficient conditional HTTP requests (ETag, Last-Modified headers)
- Local state persistence to avoid duplicate notifications
- Scales easily to 100+ status pages without performance degradation
"""

import feedparser
import time
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, Set, Optional, List, Tuple
from dataclasses import dataclass
import requests
from html.parser import HTMLParser


@dataclass
class StatusUpdate:
    """Represents a status update incident"""
    incident_id: str
    title: str
    status: str
    affected_services: list
    description: str
    timestamp: str
    link: str


class HTMLStripper(HTMLParser):
    """Strip HTML tags from text"""
    def __init__(self):
        super().__init__()
        self.text = []
    
    def handle_data(self, data):
        self.text.append(data)
    
    def get_text(self):
        return ''.join(self.text)


class StatusPageMonitor:
    """
    Monitors status pages via RSS/Atom feeds.
    Uses conditional requests and local state tracking for efficiency.
    """
    
    def __init__(self, feed_url: str, state_file: str = "status_state.json"):
        self.feed_url = feed_url
        self.state_file = Path(state_file)
        self.seen_incidents: Set[str] = self._load_state()
        self.etag: Optional[str] = None
        self.last_modified: Optional[str] = None
        
    def _load_state(self) -> Set[str]:
        """Load previously seen incident IDs"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    data = json.load(f)
                    return set(data.get('seen_incidents', []))
            except Exception as e:
                print(f"Warning: Could not load state: {e}")
        return set()
    
    def _save_state(self):
        """Save seen incident IDs to disk"""
        try:
            with open(self.state_file, 'w') as f:
                json.dump({'seen_incidents': list(self.seen_incidents)}, f)
        except Exception as e:
            print(f"Warning: Could not save state: {e}")
    
    def _strip_html(self, html_text: str) -> str:
        """Remove HTML tags from text"""
        stripper = HTMLStripper()
        stripper.feed(html_text)
        return stripper.get_text().strip()
    
    def _parse_description(self, description: str) -> Tuple[str, List[str]]:
        """Extract status and affected services from description"""
        clean_text = self._strip_html(description)
        
        # Extract status
        status = "Unknown"
        if "Status:" in clean_text:
            status_line = clean_text.split("Status:")[1].split("\n")[0].strip()
            status = status_line
        
        # Extract affected services
        services = []
        if "Affected components" in clean_text:
            lines = clean_text.split("Affected components")[1].split("\n")
            for line in lines:
                line = line.strip()
                if line and not line.startswith("Status"):
                    # Remove operational/status markers
                    service = line.replace("(Operational)", "").replace("(Degraded)", "").strip()
                    if service:
                        services.append(service)
        
        return status, services
    
    def _generate_incident_id(self, entry: Dict) -> str:
        """Generate unique ID for an incident"""
        # Use GUID if available, otherwise hash the link
        if hasattr(entry, 'guid'):
            return entry.guid
        elif hasattr(entry, 'id'):
            return entry.id
        else:
            return hashlib.md5(entry.link.encode()).hexdigest()
    
    def fetch_updates(self) -> List[StatusUpdate]:
        """
        Fetch new status updates from RSS feed.
        Uses ETag and Last-Modified headers for efficient polling.
        
        Returns:
            List of new StatusUpdate objects
        """
        headers = {}
        if self.etag:
            headers['If-None-Match'] = self.etag
        if self.last_modified:
            headers['If-Modified-Since'] = self.last_modified
        
        try:
            # Fetch with conditional headers
            response = requests.get(self.feed_url, headers=headers, timeout=10)
            
            # 304 Not Modified - no changes
            if response.status_code == 304:
                return []
            
            # Update cache headers
            self.etag = response.headers.get('ETag')
            self.last_modified = response.headers.get('Last-Modified')
            
            # Parse feed
            feed = feedparser.parse(response.content)
            
            new_updates = []
            
            for entry in feed.entries:
                incident_id = self._generate_incident_id(entry)
                
                # Skip if already seen
                if incident_id in self.seen_incidents:
                    continue
                
                # Mark as seen
                self.seen_incidents.add(incident_id)
                
                # Parse entry
                status, services = self._parse_description(entry.get('description', ''))
                
                update = StatusUpdate(
                    incident_id=incident_id,
                    title=entry.get('title', 'No title'),
                    status=status,
                    affected_services=services,
                    description=self._strip_html(entry.get('description', '')),
                    timestamp=entry.get('published', entry.get('updated', datetime.now().isoformat())),
                    link=entry.get('link', '')
                )
                
                new_updates.append(update)
            
            # Save state after processing
            if new_updates:
                self._save_state()
            
            return new_updates
            
        except Exception as e:
            print(f"Error fetching updates: {e}")
            return []
    
    def format_update(self, update: StatusUpdate) -> str:
        """Format status update for console output"""
        timestamp = update.timestamp
        # Parse timestamp if it's a full datetime string
        try:
            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            timestamp = dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            pass
        
        services_str = ', '.join(update.affected_services) if update.affected_services else 'Unknown'
        
        output = f"[{timestamp}] Incident: {update.title}\n"
        output += f"  Status: {update.status}\n"
        output += f"  Affected Services: {services_str}\n"
        output += f"  Link: {update.link}\n"
        
        return output


class MultiStatusMonitor:
    """
    Manages multiple status page monitors.
    Easily scales to 100+ status pages with isolated state tracking.
    """
    
    def __init__(self):
        self.monitors: Dict[str, StatusPageMonitor] = {}
    
    def add_monitor(self, name: str, feed_url: str):
        """Add a new status page to monitor"""
        state_file = f"status_state_{name.lower().replace(' ', '_')}.json"
        self.monitors[name] = StatusPageMonitor(feed_url, state_file)
        print(f"[+] Added monitor: {name}")
    
    def check_all(self) -> List[Tuple[str, StatusUpdate]]:
        """Check all monitored status pages for updates"""
        all_updates = []
        
        for name, monitor in self.monitors.items():
            updates = monitor.fetch_updates()
            for update in updates:
                all_updates.append((name, update))
        
        return all_updates
    
    def run(self, interval: int = 60):
        """
        Run continuous monitoring loop.
        
        Args:
            interval: Check interval in seconds (default: 60)
        """
        print(f"\n{'='*80}")
        print(f"[*] Starting Status Monitor")
        print(f"{'='*80}")
        print(f"Monitoring {len(self.monitors)} status page(s)")
        print(f"Check interval: {interval} seconds")
        print(f"Press Ctrl+C to stop\n")
        
        poll_count = 0
        
        try:
            while True:
                poll_count += 1
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                print(f"--- Poll #{poll_count} at {timestamp} ---")
                
                updates = self.check_all()
                
                if updates:
                    print(f"\n[!] Found {len(updates)} new update(s):\n")
                    
                    for provider_name, update in updates:
                        monitor = self.monitors[provider_name]
                        print(f"[{provider_name}]")
                        print(monitor.format_update(update))
                else:
                    print("[*] No new updates")
                
                print(f"Next check in {interval}s...")
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n\n[STOP] Monitoring stopped.")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Track OpenAI Status Page for incidents and updates"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Check interval in seconds (default: 60)"
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Run in continuous monitoring mode (otherwise checks once)"
    )
    parser.add_argument(
        "--anthropic",
        action="store_true",
        help="Also monitor Anthropic status page"
    )
    parser.add_argument(
        "--github",
        action="store_true",
        help="Also monitor GitHub status page"
    )
    
    args = parser.parse_args()
    
    # Create multi-monitor instance
    monitor_system = MultiStatusMonitor()
    
    # Add OpenAI status page
    monitor_system.add_monitor(
        name="OpenAI",
        feed_url="https://status.openai.com/feed.rss"
    )
    
    # Add optional providers
    if args.anthropic:
        monitor_system.add_monitor(
            name="Anthropic",
            feed_url="https://status.anthropic.com/feed.rss"
        )
    
    if args.github:
        monitor_system.add_monitor(
            name="GitHub",
            feed_url="https://www.githubstatus.com/history.rss"
        )
    
    # Run check(s)
    if args.continuous:
        monitor_system.run(interval=args.interval)
    else:
        print("Checking for status updates...\n")
        updates = monitor_system.check_all()
        
        if updates:
            print(f"Found {len(updates)} update(s):\n")
            for provider_name, update in updates:
                monitor = monitor_system.monitors[provider_name]
                print(f"[{provider_name}]")
                print(monitor.format_update(update))
                print()
        else:
            print("[*] No new updates found.\n")


if __name__ == "__main__":
    main()
