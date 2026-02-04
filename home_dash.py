#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# home-dash - Simple home dashboard for macOS
# Copyright (C) 2026 Daniel Nylander <daniel@danielnylander.se>
"""
home-dash - Home dashboard widget for macOS

Shows:
- Current weather
- Upcoming calendar events
- Public transit departures
- Time and date

Can run as a menubar app or output to terminal.
"""

import argparse
import gettext
import json
import locale
import os
import sys
import time
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List

__version__ = "1.0.0"

# Translation setup
DOMAIN = "home-dash"

_possible_locale_dirs = [
    Path("/usr/share/home-dash/locale"),
    Path(__file__).parent / "locale",
]
LOCALE_DIR = None
for _dir in _possible_locale_dirs:
    if _dir.is_dir() and (list(_dir.glob("*/LC_MESSAGES")) or list(_dir.glob("*.pot"))):
        LOCALE_DIR = _dir
        break

try:
    lang = locale.getlocale()[0]
    if lang:
        lang = lang.split('_')[0]
    if LOCALE_DIR:
        translation = gettext.translation(DOMAIN, LOCALE_DIR, languages=[lang], fallback=True)
        _ = translation.gettext
    else:
        _ = lambda x: x
except:
    _ = lambda x: x


@dataclass
class Weather:
    location: str
    temperature: float
    condition: str
    icon: str


@dataclass
class CalendarEvent:
    title: str
    start: datetime
    location: str = ""


@dataclass
class Transit:
    line: str
    destination: str
    departure: str
    minutes: int


def get_weather(location: str = "Stockholm") -> Optional[Weather]:
    """Fetch weather from wttr.in (free, no API key)."""
    try:
        url = f"https://wttr.in/{location}?format=j1"
        req = urllib.request.Request(url, headers={'User-Agent': 'home-dash'})
        response = urllib.request.urlopen(req, timeout=10)
        data = json.loads(response.read().decode())
        
        current = data['current_condition'][0]
        temp = float(current['temp_C'])
        condition = current['weatherDesc'][0]['value']
        
        # Map conditions to emoji
        condition_lower = condition.lower()
        if 'sun' in condition_lower or 'clear' in condition_lower:
            icon = "☀️"
        elif 'cloud' in condition_lower:
            icon = "☁️"
        elif 'rain' in condition_lower:
            icon = "🌧️"
        elif 'snow' in condition_lower:
            icon = "❄️"
        elif 'thunder' in condition_lower:
            icon = "⛈️"
        else:
            icon = "🌤️"
        
        return Weather(
            location=data['nearest_area'][0]['areaName'][0]['value'],
            temperature=temp,
            condition=condition,
            icon=icon
        )
    except Exception as e:
        return None


def get_calendar_events() -> List[CalendarEvent]:
    """Get upcoming calendar events from macOS Calendar (simplified)."""
    events = []
    try:
        # Use AppleScript to get events
        import subprocess
        script = '''
        tell application "Calendar"
            set today to current date
            set endDate to today + (2 * days)
            set eventList to {}
            repeat with cal in calendars
                set calEvents to (every event of cal whose start date >= today and start date <= endDate)
                repeat with evt in calEvents
                    set eventList to eventList & {{summary of evt, start date of evt}}
                end repeat
            end repeat
            return eventList
        end tell
        '''
        result = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=10)
        # Parse would go here - simplified for now
    except:
        pass
    return events


def get_transit(stop_id: str = "9192") -> List[Transit]:
    """Get transit departures (placeholder - would use SL API for Stockholm)."""
    # This would use SL's API for real implementation
    # For now, return sample data
    return [
        Transit("🚇 17", "Åkeshov", "5 min", 5),
        Transit("🚇 17", "Skarpnäck", "8 min", 8),
        Transit("🚌 74", "Mariatorget", "3 min", 3),
    ]


def format_text(weather: Optional[Weather], events: List[CalendarEvent], transit: List[Transit]) -> str:
    """Format dashboard as text."""
    lines = []
    now = datetime.now()
    
    # Header
    lines.append("╔══════════════════════════════════════╗")
    lines.append(f"║  🏠 home-dash  {now.strftime('%Y-%m-%d %H:%M')}  ║")
    lines.append("╠══════════════════════════════════════╣")
    
    # Weather
    if weather:
        lines.append(f"║  {weather.icon} {weather.temperature:.0f}°C - {weather.condition:<18} ║")
        lines.append(f"║     {weather.location:<32} ║")
    else:
        lines.append(f"║  ❓ {_('Weather unavailable'):<33} ║")
    
    lines.append("╠══════════════════════════════════════╣")
    
    # Transit
    lines.append(f"║  🚌 {_('Departures'):<33} ║")
    for t in transit[:4]:
        line = f"{t.line} {t.destination}"
        lines.append(f"║     {line:<25} {t.departure:>6} ║")
    
    lines.append("╚══════════════════════════════════════╝")
    
    return '\n'.join(lines)


def format_json(weather: Optional[Weather], events: List[CalendarEvent], transit: List[Transit]) -> str:
    """Format dashboard as JSON."""
    return json.dumps({
        "timestamp": datetime.now().isoformat(),
        "weather": {
            "location": weather.location if weather else None,
            "temperature": weather.temperature if weather else None,
            "condition": weather.condition if weather else None,
        } if weather else None,
        "transit": [{"line": t.line, "destination": t.destination, "minutes": t.minutes} for t in transit],
        "events": [{"title": e.title, "start": e.start.isoformat()} for e in events]
    }, indent=2, ensure_ascii=False)


def format_html(weather: Optional[Weather], events: List[CalendarEvent], transit: List[Transit]) -> str:
    """Format dashboard as HTML widget."""
    now = datetime.now()
    
    weather_html = ""
    if weather:
        weather_html = f'''
        <div class="card weather">
            <div class="weather-icon">{weather.icon}</div>
            <div class="weather-temp">{weather.temperature:.0f}°C</div>
            <div class="weather-cond">{weather.condition}</div>
            <div class="weather-loc">{weather.location}</div>
        </div>'''
    
    transit_html = ""
    for t in transit[:5]:
        transit_html += f'''
            <div class="transit-row">
                <span class="transit-line">{t.line}</span>
                <span class="transit-dest">{t.destination}</span>
                <span class="transit-time">{t.departure}</span>
            </div>'''
    
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>home-dash</title>
    <style>
        :root {{
            --bg: #1a1a2e;
            --card: #16213e;
            --text: #eee;
            --accent: #3498db;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', sans-serif;
            background: var(--bg);
            color: var(--text);
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{ max-width: 400px; margin: 0 auto; }}
        .header {{
            text-align: center;
            margin-bottom: 20px;
        }}
        .time {{
            font-size: 3em;
            font-weight: 200;
        }}
        .date {{
            opacity: 0.7;
            font-size: 1.1em;
        }}
        .card {{
            background: var(--card);
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 15px;
        }}
        .weather {{
            text-align: center;
        }}
        .weather-icon {{
            font-size: 4em;
        }}
        .weather-temp {{
            font-size: 2.5em;
            font-weight: 200;
        }}
        .weather-cond {{
            opacity: 0.8;
        }}
        .weather-loc {{
            opacity: 0.6;
            font-size: 0.9em;
            margin-top: 5px;
        }}
        .section-title {{
            font-size: 0.85em;
            text-transform: uppercase;
            opacity: 0.6;
            margin-bottom: 10px;
            letter-spacing: 1px;
        }}
        .transit-row {{
            display: flex;
            align-items: center;
            padding: 8px 0;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        .transit-row:last-child {{ border-bottom: none; }}
        .transit-line {{
            width: 60px;
            font-weight: 500;
        }}
        .transit-dest {{
            flex: 1;
        }}
        .transit-time {{
            color: var(--accent);
            font-weight: 500;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="time">{now.strftime('%H:%M')}</div>
            <div class="date">{now.strftime('%A, %d %B %Y')}</div>
        </div>
        {weather_html}
        <div class="card">
            <div class="section-title">🚌 {_('Departures')}</div>
            {transit_html}
        </div>
    </div>
    <script>
        // Auto-refresh every minute
        setTimeout(() => location.reload(), 60000);
    </script>
</body>
</html>'''


class TranslatedHelpFormatter(argparse.RawDescriptionHelpFormatter):
    def start_section(self, heading):
        translations = {
            'positional arguments': _('positional arguments'),
            'options': _('options'),
        }
        heading = translations.get(heading, heading)
        super().start_section(heading)


def main():
    parser = argparse.ArgumentParser(
        description=_('home-dash - Home dashboard for macOS'),
        add_help=False,
        formatter_class=TranslatedHelpFormatter,
        epilog=_("""
Examples:
  home-dash                           # Show dashboard in terminal
  home-dash -f html -o dash.html      # Generate HTML widget
  home-dash --location "Göteborg"     # Different city
        """)
    )
    
    parser.add_argument('-f', '--format', choices=['text', 'json', 'html'], default='text',
                        help=_('Output format (default: text)'))
    parser.add_argument('-o', '--output', metavar='FILE', help=_('Save to file'))
    parser.add_argument('--location', default='Stockholm', help=_('Weather location (default: Stockholm)'))
    parser.add_argument('--stop', default='9192', help=_('Transit stop ID'))
    parser.add_argument('-h', '--help', action='help', help=_('Show this help message and exit'))
    parser.add_argument('-v', '--version', action='version', version=f'%(prog)s {__version__}',
                        help=_('Show version number and exit'))
    
    args = parser.parse_args()
    
    # Fetch data
    weather = get_weather(args.location)
    events = get_calendar_events()
    transit = get_transit(args.stop)
    
    # Format output
    if args.format == 'json':
        output = format_json(weather, events, transit)
    elif args.format == 'html':
        output = format_html(weather, events, transit)
    else:
        output = format_text(weather, events, transit)
    
    # Output
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(_("📄 Saved to: {file}").format(file=args.output))
    else:
        print(output)


if __name__ == '__main__':
    main()
