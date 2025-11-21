# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python-based scraper and offline viewer for calisthenics workout spots from calisthenics-parks.com. The project uses a multi-stage pipeline to collect comprehensive spot data (basic info, details, images) with parallel processing for efficiency.

## Setup

Install dependencies:
```bash
pip install -r requirements.txt
```

The project uses a virtual environment located in `.venv/`.

## Main Scripts

The project uses a multi-stage pipeline for data collection:

### 1. fetch_all_spots.py
Fetches basic spot data from the API endpoint using pagination.

**Usage:**
```bash
python3 fetch_all_spots.py
```

**Purpose:** Initial data collection from API (id, basic location, title)
**Output:** Creates JSON file with basic spot data

### 2. enhance_spot_details.py
Scrapes individual spot pages to add detailed information.

**Usage:**
```bash
python3 enhance_spot_details.py
```

**Key options:**
- `-w/--workers`: Number of parallel workers (default: 5)
- `-d/--delay`: Delay between requests per worker (default: 0.2s)

**Purpose:** Enriches spots with lat, lon, address, equipment, disciplines, features
**Architecture:** Same parallel pattern as fetch_by_ids_parallel.py

### 3. fetch_images.py
Extracts image URLs from spot pages.

**Usage:**
```bash
python3 fetch_images.py
```

**Key options:**
- `-w/--workers`: Number of parallel workers (default: 5)
- `-d/--delay`: Delay between requests per worker (default: 0.2s)

**Purpose:** Adds image URLs to spots without them
**Details:** Extracts from `<div id="links">` on individual spot pages

### 4. retry_failed_images.py
Retries image fetching for spots that failed or timed out.

**Usage:**
```bash
python3 retry_failed_images.py
```

**Key options:**
- `-w/--workers`: Number of parallel workers (default: 3, conservative)
- `-d/--delay`: Delay between requests (default: 0.3s, slower for retries)

**Purpose:** Handles transient failures in image fetching

### 5. fetch_by_ids_parallel.py
Original parallel scraper that fetches spot data by ID.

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

### 6. view_spots.py
Offline viewer for browsing downloaded spot data.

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

## Data Collection Workflow

The typical data collection workflow is:

1. **Initial fetch:** Run `fetch_all_spots.py` to get all spots from API
2. **Enhance details:** Run `enhance_spot_details.py` to scrape individual pages for coordinates, equipment, etc.
3. **Add images:** Run `fetch_images.py` to extract image URLs
4. **Retry failures:** Run `retry_failed_images.py` to handle any transient failures

All scripts automatically:
- Load existing data to avoid duplicates
- Skip already-processed spots
- Save progress periodically
- Can be interrupted and resumed

## Key Technical Patterns

1. **Parallel Processing**: Uses ThreadPoolExecutor with configurable worker count for efficient bulk fetching
2. **Thread Safety**: All shared state access is protected by locks (stats_lock, save_lock)
3. **Session Management**: Each worker thread gets its own requests.Session initialized with base URL
4. **Progress Tracking**: Real-time progress with ETA calculations and periodic saves
5. **Rate Limiting**: Per-worker delays to be respectful to the server (effective rate = workers/delay)
6. **Resumable Operations**: Checks existing data to avoid re-fetching, allows starting from specific index
7. **Geographic Search**: Haversine formula for accurate distance calculations between coordinates
8. **Error Handling**: Returns 'timeout', 'error', or None for failures; tracks statistics separately

## Files

### Scripts
- `fetch_all_spots.py`: Initial API fetch for all spots
- `enhance_spot_details.py`: Scrape individual pages for details
- `fetch_images.py`: Extract image URLs from spot pages
- `retry_failed_images.py`: Retry failed image fetches
- `fetch_by_ids_parallel.py`: Original ID-based parallel scraper
- `view_spots.py`: Offline viewer with search capabilities

### Data Files
- `calisthenics_parks_final.json`: Complete spot data with all details
- `calisthenics_parks_spots.json`: Intermediate data file
- `missing_ids.txt`: List of spot IDs to fetch (~158KB)

### Configuration
- `requirements.txt`: Python dependencies (requests, beautifulsoup4)
- `.venv/`: Python virtual environment