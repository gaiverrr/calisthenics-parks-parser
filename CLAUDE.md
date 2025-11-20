# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python-based scraper and offline viewer for calisthenics workout spots from calisthenics-parks.com. The project consists of two main scripts that work together: a parallel fetcher for downloading spot data and an offline viewer for browsing the data.

## Setup

Install dependencies:
```bash
pip install -r requirements.txt
```

The project uses a virtual environment located in `.venv/`.

## Main Scripts

### fetch_by_ids_parallel.py
Parallel scraper that fetches spot data by ID from calisthenics-parks.com.

**Usage:**
```bash
python3 fetch_by_ids_parallel.py -i missing_ids.txt -o calisthenics_spots.json
```

**Key options:**
- `-w/--workers`: Number of parallel workers (default: 10)
- `-d/--delay`: Delay between requests per worker (default: 0.1s)
- `--start`: Start from specific index
- `--limit`: Limit number of spots to fetch

**Architecture:**
- Uses ThreadPoolExecutor for parallel fetching
- Each worker thread gets its own requests.Session
- Thread-safe with locks for shared state (stats_lock, save_lock, session_lock)
- Progress is saved periodically to avoid data loss
- Rate limiting via per-worker delays

### view_spots.py
Offline viewer for browsing downloaded spot data without internet.

**Usage:**
```bash
# Interactive mode
python3 view_spots.py

# Command-line search by location
python3 view_spots.py --lat 40.7128 --lon -74.0060 --radius 5

# Search by city
python3 view_spots.py --city "New York"

# Search by equipment
python3 view_spots.py --equipment "pull up bar"

# View specific spot
python3 view_spots.py --id 30164
```

**Key functions:**
- `calculate_distance()`: Haversine formula for GPS distance calculation
- `search_by_location()`: Find spots within radius of coordinates
- `search_by_city()`: Text search in address/title fields
- `search_by_equipment()`: Search in spot details equipment list
- `interactive_mode()`: CLI menu interface

## Data Structure

The scraped data is stored in `calisthenics_spots.json` with this structure:

```json
[
  {
    "id": 30164,
    "title": "Fitness Trail - New York City - Maspeth Park",
    "lat": 40.731743,
    "lon": -73.924958,
    "address": "5418 43rd Street, Astoria, New York 11378, United States",
    "details": {
      "equipment": ["Pull Up Bars", "Parallel Bars"],
      "disciplines": ["Calisthenics/Street Workout", "Outdoor Fitness"],
      "description": "...",
      "features": {
        "type": "outdoor",
        "manufacturer": "Kompan",
        "illuminated": true
      },
      "images": ["https://..."],
      "rating": 3
    }
  }
]
```

## Scraping Implementation Details

The `fetch_by_ids_parallel.py` script:
- Extracts data from HTML pages using BeautifulSoup
- Uses regex to find coordinates in JavaScript embedded in page scripts
- Creates a session for the base URL before scraping to handle any session requirements
- Handles 404s gracefully (spot doesn't exist)
- Returns 'timeout' or 'error' strings for error cases
- Tracks statistics: found, not_found, errors

## Key Technical Patterns

1. **Parallel Processing**: Uses ThreadPoolExecutor with configurable worker count for efficient bulk fetching
2. **Thread Safety**: All shared state access is protected by locks
3. **Progress Tracking**: Real-time progress with ETA calculations and periodic saves
4. **Rate Limiting**: Per-worker delays to be respectful to the server (effective rate = workers/delay)
5. **Resumable Operations**: Checks existing data to avoid re-fetching, allows starting from specific index
6. **Geographic Search**: Haversine formula for accurate distance calculations between coordinates

## Files

- `calisthenics_spots.json`: Downloaded spot data (not in version control, ~630KB)
- `missing_ids.txt`: List of spot IDs to fetch (~158KB)
- `requirements.txt`: Python dependencies (requests, beautifulsoup4)
- `.venv/`: Python virtual environment