# Usage Instructions

## Project Files

- **fetch_by_ids_parallel.py** - Main parallel fetcher script
- **calisthenics_spots.json** - Collected workout spots data
- **missing_ids.txt** - List of spot IDs still to fetch
- **view_spots.py** - Offline viewer to search spots
- **requirements.txt** - Python dependencies

## How to Run the Fetcher

### Basic Usage (Verbose Console Output)

```bash
python3 fetch_by_ids_parallel.py
```

This will:
- Show progress updates in the console every ~20-25 seconds
- Display: processed count, found/not found/errors, rate, ETA
- Auto-save progress periodically to `calisthenics_spots.json`
- Resume automatically from where it left off if interrupted

### Custom Options

```bash
python3 fetch_by_ids_parallel.py -w 5 -d 0.2
```

**Options:**
- `-w, --workers <num>` - Number of parallel workers (default: 10)
  - More workers = faster, but more aggressive
  - Recommended: 5-10 workers

- `-d, --delay <seconds>` - Delay between requests per worker (default: 0.1)
  - Higher delay = more polite to server
  - Recommended: 0.2 seconds

- `-i, --input <file>` - Input file with missing IDs (default: missing_ids.txt)

- `-o, --output <file>` - Output JSON file (default: calisthenics_spots.json)

### Example Commands

**Conservative (polite to server):**
```bash
python3 fetch_by_ids_parallel.py -w 3 -d 0.3
```

**Balanced (recommended):**
```bash
python3 fetch_by_ids_parallel.py -w 5 -d 0.2
```

**Aggressive (faster):**
```bash
python3 fetch_by_ids_parallel.py -w 10 -d 0.1
```

### Progress Output Example

```
Loading existing data from calisthenics_spots.json...
Loaded 4860 existing spots

Loading missing IDs from missing_ids.txt...
Will fetch 26662 missing spots
Using 5 parallel workers
Delay per worker: 0.2s
Effective rate: ~25.0 req/sec

Split into 252 chunks of ~108 IDs each
Starting parallel fetch...

Progress: 540/26662 (2.0%) | Found: 100 | Not found: 585 | Errors: 6 | Rate: 5.0 spots/sec | ETA: 89.0 min
  ✓ Saved progress to calisthenics_spots.json
Progress: 648/26662 (2.4%) | Found: 120 | Not found: 710 | Errors: 8 | Rate: 5.1 spots/sec | ETA: 86.3 min
...
```

## Resume After Interruption

If the script stops (Ctrl+C, network issue, etc.), just run it again:

```bash
python3 fetch_by_ids_parallel.py
```

It will automatically:
- Load existing spots from `calisthenics_spots.json`
- Skip IDs that are already fetched
- Continue with remaining IDs from `missing_ids.txt`

## View/Search Spots Offline

After collecting data, use the viewer:

```bash
python3 view_spots.py
```

Features:
- Search by city/location
- Filter by equipment type
- Find spots near GPS coordinates
- View spot details

## Check Progress

While the fetcher is running, you can check in another terminal:

```bash
# Count total spots
python3 -c "import json; print(len(json.load(open('calisthenics_spots.json'))))"

# Check for duplicates
python3 -c "import json; d=json.load(open('calisthenics_spots.json')); ids=[s['id'] for s in d]; print(f'Total: {len(d)}, Unique: {len(set(ids))}')"
```

## Stop the Fetcher

Press `Ctrl+C` in the terminal where it's running. Progress will be saved automatically.
