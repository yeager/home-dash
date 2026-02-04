# home-dash

🏠 Home dashboard for macOS

Simple dashboard showing weather, transit, and time.

## Features

- **Weather** – Current conditions from wttr.in
- **Transit** – Upcoming departures (placeholder for SL API)
- **Time** – Current time and date
- **Multiple formats** – text, JSON, HTML widget
- **Localized** – Swedish and English

## Usage

```bash
# Show in terminal
home-dash

# Generate HTML widget
home-dash -f html -o ~/Desktop/dash.html

# Different location
home-dash --location "Göteborg"
```

## License

GPL-3.0-or-later
