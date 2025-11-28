# OpenAI Status Page Tracker

An efficient, scalable Python application that automatically tracks and logs service updates from the OpenAI Status Page. Uses RSS/Atom feed monitoring with intelligent state tracking to avoid redundant notifications.

## Architecture

This solution uses an **RSS/Atom feed-based event monitoring system** that enables:

- **Scalability**: Monitor 100+ status pages with minimal resource usage
- **Efficiency**: HTTP conditional requests (ETag/Last-Modified) reduce bandwidth
- **State Persistence**: Avoids duplicate notifications through local state tracking
- **Industry Standard**: RSS/Atom feeds are the standard for status page providers
- **No Polling Overhead**: Scales efficiently without excessive API calls

### Why RSS Feeds?

```
Traditional API Polling          vs          RSS Feed Monitoring
├─ Constant requests              ├─ Event-based notifications
├─ High bandwidth usage           ├─ Conditional requests (304 responses)
├─ Scales poorly 100+ providers   ├─ Scales easily to 100+ providers
└─ Inefficient for rare events    └─ Efficient - only transmit changes
```

### Architecture Diagram

```
OpenAI Status Page (Atlassian Statuspage.io)
        │
        ├─→ RSS/Atom Feed: status.openai.com/feed.rss
        │
        ▼
┌─────────────────────────────────────────┐
│     Status Page Monitor                 │
├─────────────────────────────────────────┤
│                                         │
│  ┌──────────────────────────────────┐   │
│  │ StatusPageMonitor                │   │
│  │ - Fetches RSS feed               │   │
│  │ - Uses ETag/Last-Modified        │   │
│  │ - Parses feed entries            │   │
│  └──────────────────────────────────┘   │
│            │                             │
│            ▼                             │
│  ┌──────────────────────────────────┐   │
│  │ State Tracking                   │   │
│  │ - Tracks seen incidents          │   │
│  │ - Persists to JSON file          │   │
│  │ - Prevents duplicates            │   │
│  └──────────────────────────────────┘   │
│            │                             │
│            ▼                             │
│  ┌──────────────────────────────────┐   │
│  │ Console Output                   │   │
│  │ [timestamp] Incident: ...        │   │
│  │   Status: ...                    │   │
│  │   Affected Services: ...         │   │
│  └──────────────────────────────────┘   │
│                                         │
└─────────────────────────────────────────┘
```

## Features

✅ **RSS/Atom Feed Monitoring**: Uses official OpenAI status feed  
✅ **Efficient HTTP Requests**: Conditional requests with ETag/Last-Modified headers  
✅ **State Persistence**: JSON-based state tracking to avoid duplicate alerts  
✅ **Multi-Provider Support**: Easy to add 100+ status pages  
✅ **HTML Parsing**: Extracts clean text from RSS descriptions  
✅ **Smart Incident Detection**: Identifies new and updated incidents  
✅ **Formatted Console Output**: Clear, timestamped incident information  
✅ **Graceful Shutdown**: Handles Ctrl+C properly  
✅ **Continuous Monitoring**: Optional long-running monitoring mode

## Installation

1. **Navigate to the project directory:**
   ```powershell
   cd e:\openai-status-page-tracker
   ```

2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

## Usage

### One-Time Check

```powershell
python main.py
```

### Continuous Monitoring

```powershell
python main.py --continuous
```

### Custom Polling Interval

```powershell
python main.py --continuous --interval 30
```

### Monitor Multiple Providers

```powershell
python main.py --continuous --anthropic --github
```

### All Options

```powershell
python main.py --help
```

## Output Example

```
✓ Added monitor: OpenAI
Checking for status updates...

🚨 Found 1 new update(s):

[OpenAI]
[2025-11-15 08:53:03] Incident: Subset of Batch API jobs stuck in finalizing state
  Status: Resolved
  Affected Services: Batch
  Link: https://status.openai.com/incidents/01KA22C8G0G4EZG5YEJ4FRTWRA
```

### Continuous Mode Output

```
✓ Added monitor: OpenAI

================================================================================
🔍 Starting Status Monitor
================================================================================
Monitoring 1 status page(s)
Check interval: 60 seconds
Press Ctrl+C to stop

--- Poll #1 at 2025-11-15 08:52:00 ---
✓ No new updates
Next check in 60s...

--- Poll #2 at 2025-11-15 08:53:00 ---

🚨 Found 2 new update(s):

[OpenAI]
[2025-11-15 08:53:03] Incident: Chat Completions - Degraded Performance
  Status: Investigating
  Affected Services: Chat Completions API
  Link: https://status.openai.com/incidents/...

[OpenAI]
[2025-11-15 08:53:15] Incident: Batch API - Resolved
  Status: Resolved
  Affected Services: Batch
  Link: https://status.openai.com/incidents/...
```

## Configuration

### Polling Intervals

| Use Case | Interval | Command |
|----------|----------|---------|
| Real-time monitoring | 30 seconds | `--interval 30 --continuous` |
| Standard monitoring | 60 seconds | `--continuous` (default) |
| Infrequent checks | 5 minutes | `--interval 300 --continuous` |
| One-time check | N/A | (default, no continuous flag) |

## Multi-Provider Monitoring

To monitor multiple status pages efficiently:

```powershell
# Monitor OpenAI, Anthropic, and GitHub
python main.py --continuous --anthropic --github --interval 60
```

Supported providers:
- **OpenAI** (always enabled): `status.openai.com/feed.rss`
- **Anthropic** (`--anthropic`): `status.anthropic.com/feed.rss`
- **GitHub** (`--github`): `www.githubstatus.com/history.rss`

### Adding More Providers

Edit `main.py` in the `main()` function to add more feeds:

```python
monitor_system.add_monitor(
    name="AWS",
    feed_url="https://status.aws.amazon.com/rss/all.rss"
)

monitor_system.add_monitor(
    name="Vercel",
    feed_url="https://www.vercelstatus.com/history.rss"
)
```

## How It Works

### 1. Feed Fetching

The application fetches the RSS feed from the status page provider:

```
GET https://status.openai.com/feed.rss
If-None-Match: "abc123"
If-Modified-Since: Wed, 15 Nov 2025 08:52:00 GMT
```

### 2. Efficient Caching

When the feed hasn't changed, the server responds with:

```
HTTP/1.1 304 Not Modified
```

No data is transmitted, saving bandwidth.

### 3. State Tracking

When new entries are found, they're added to the state file:

```json
{
  "seen_incidents": [
    "incident_001",
    "incident_002",
    "incident_003"
  ]
}
```

### 4. Duplicate Prevention

Before reporting an incident, the application checks if it's already been seen:

```python
if incident_id in self.seen_incidents:
    continue  # Skip - already reported
```

## Performance

### Bandwidth Usage

- **Per check** (no changes): ~1KB (304 response)
- **Per check** (with new incidents): ~5-10KB
- **100 status pages** (60s interval): ~1-10 KB/min

### Comparison: 100 Status Pages

| Method | Requests/min | Bandwidth/min | Scalable? |
|--------|-------------|---------------|-----------|
| API polling every 60s | 100 | 100-500 KB | ❌ No |
| RSS with ETag 60s | 100 | 1-50 KB | ✅ Yes |
| RSS with ETag 300s | 20 | 0.2-10 KB | ✅ Yes |

## Project Structure

```
openai-status-page-tracker/
├── main.py                      # Main application (single file)
├── requirements.txt             # Dependencies
├── README.md                    # This file
└── status_state_*.json          # State files (created at runtime)
```

## Dependencies

- `feedparser>=6.0.11` - Parse RSS/Atom feeds
- `requests>=2.31.0` - HTTP client with conditional request support

## Troubleshooting

### No updates appearing

1. **Check OpenAI's status page**: Visit https://status.openai.com to see if there are recent incidents
2. **Run one-time check**: `python main.py` to see if any updates are detected
3. **Verify state file**: Check `status_state_openai.json` - it may have cached all incidents
4. **Clear state**: Delete `status_state_*.json` files to reset and see all incidents

### Too many duplicate alerts

1. **Clear state files**: The state tracking prevents duplicates; delete JSON files to reset
2. **Check timestamps**: Verify the state file has recent incidents

### HTTP errors

The application automatically retries with exponential backoff. Check:

1. Network connectivity to `status.openai.com`
2. Firewall/proxy blocking outgoing HTTPS requests
3. Rate limits (unlikely with RSS feeds, but possible)

## Advanced Usage

### Adding Custom Handlers

Extend the `StatusPageMonitor` class to implement custom notification logic:

```python
class EmailNotifier(StatusPageMonitor):
    def fetch_updates(self):
        updates = super().fetch_updates()
        for update in updates:
            self.send_email(update)
        return updates
    
    def send_email(self, update):
        # Send email notification
        pass
```

### Logging to File

To persist incidents to a log file, modify the output:

```python
updates = monitor_system.check_all()

with open('incidents.log', 'a') as f:
    for provider_name, update in updates:
        f.write(f"{provider_name}: {update.title}\n")
```

## Performance Tuning

### For Production Deployments

```powershell
# Monitor 50 status pages every 5 minutes
python main.py --continuous --interval 300
```

### For Development

```powershell
# Quick feedback during testing
python main.py --continuous --interval 10
```

## License

MIT License - Feel free to use and modify for your needs

## References

- [OpenAI Status Page](https://status.openai.com)
- [OpenAI Status Feed](https://status.openai.com/feed.rss)
- [Statuspage.io](https://www.statuspage.io/)
- [RSS Specification](https://tools.ietf.org/html/rfc4287)
- [HTTP Conditional Requests](https://developer.mozilla.org/en-US/docs/Web/HTTP/Conditional_requests)
