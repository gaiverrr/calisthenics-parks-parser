# Calisthenics Parks Offline Scraper

Download and browse calisthenics workout spots from [calisthenics-parks.com](https://calisthenics-parks.com) for offline access.

## Features

- Download all workout spots with detailed information
- Search by location (GPS coordinates) with radius
- Search by city name
- Search by equipment type
- View detailed spot information offline
- Interactive command-line interface
- Respectful scraping with configurable delays

## Installation

1. Install Python 3.7 or higher

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Step 1: Download the Data

Run the scraper to download all spots:

```bash
python3 calisthenics_scraper.py
```

This will:
- Fetch all spots from the API
- Download detailed information for each spot
- Save everything to `calisthenics_spots.json`

**Options:**

```bash
# Custom output file
python3 calisthenics_scraper.py -o my_spots.json

# Faster scraping (skip detailed info)
python3 calisthenics_scraper.py --no-details

# Slower scraping (more respectful to server)
python3 calisthenics_scraper.py -d 1.0
```

**Note:** Scraping all spots with details may take 30-60 minutes depending on the total number of spots. Be patient and respectful to the server.

### Step 2: Browse Offline

Once downloaded, use the viewer to search and browse spots without internet:

#### Interactive Mode

```bash
python3 view_spots.py
```

This opens an interactive menu where you can:
1. Search by GPS coordinates and radius
2. Search by city name
3. Search by equipment type
4. Browse all spots
5. View detailed info for specific spots

#### Command-Line Mode

Search by location:
```bash
python3 view_spots.py --lat 40.7128 --lon -74.0060 --radius 5
```

Search by city:
```bash
python3 view_spots.py --city "New York"
```

Search by equipment:
```bash
python3 view_spots.py --equipment "pull up bar"
```

View specific spot:
```bash
python3 view_spots.py --id 30164
```

## Data Structure

The scraper saves data in JSON format with the following structure:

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
      "description": "Great park with a large space...",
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

## Examples

### Find workout spots near your location:

1. Get your GPS coordinates (use your phone or Google Maps)
2. Run:
```bash
python3 view_spots.py --lat YOUR_LAT --lon YOUR_LON --radius 10
```

### Find all spots in your city:

```bash
python3 view_spots.py --city "Sydney"
```

### Find spots with specific equipment:

```bash
python3 view_spots.py --equipment "monkey bars"
```

## Tips

- Run the scraper occasionally to update your local data
- Use `--no-details` flag for faster initial download, then re-run with details later
- Increase delay (`-d 2.0`) if you get rate-limited
- The data file can be large (several MB) depending on total spots

## Troubleshooting

**"Module not found" error:**
```bash
pip install -r requirements.txt
```

**"File not found" when running viewer:**
Make sure you've run the scraper first:
```bash
python3 calisthenics_scraper.py
```

**Scraper stops unexpectedly:**
- Check your internet connection
- Increase delay: `python3 calisthenics_scraper.py -d 1.0`
- Run again - it will continue from where it left off (if implemented)

## Ethical Use

This scraper is designed for personal offline access to public data. Please:
- Use reasonable delays between requests (default: 0.5s)
- Don't run multiple instances simultaneously
- Don't redistribute the scraped data commercially
- Respect the website's terms of service

## License

MIT License - Use at your own risk
