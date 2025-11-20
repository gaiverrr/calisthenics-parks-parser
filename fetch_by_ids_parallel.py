#!/usr/bin/env python3
"""
Fetch spots by ID in parallel to speed up the process
"""

import requests
import json
import time
import sys
from bs4 import BeautifulSoup
from typing import Dict, Optional, List
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

class ParallelSpotFetcher:
    BASE_URL = "https://calisthenics-parks.com"

    def __init__(self, delay: float = 0.1, workers: int = 10):
        self.delay = delay
        self.workers = workers
        self.session_lock = threading.Lock()
        self.save_lock = threading.Lock()
        self.stats_lock = threading.Lock()
        self.found = 0
        self.not_found = 0
        self.errors = 0

    def create_session(self):
        """Create a new session for each worker thread"""
        session = requests.Session()
        session.headers.update({
            'accept': 'application/json',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        })
        # Initialize session
        try:
            session.get(self.BASE_URL, timeout=30)
        except:
            pass
        return session

    def fetch_spot_by_id(self, spot_id: int, session: requests.Session) -> Optional[Dict]:
        """Fetch a single spot by ID"""
        url = f"{self.BASE_URL}/spots/{spot_id}"

        try:
            time.sleep(self.delay)  # Rate limiting
            response = session.get(url, timeout=10)

            # If 404, spot doesn't exist
            if response.status_code == 404:
                return None

            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # Extract basic data from page
            spot = {'id': spot_id}

            # Extract title
            title_elem = soup.find('h1')
            if title_elem:
                spot['title'] = title_elem.get_text(strip=True)

            # Extract coordinates from scripts
            for script in soup.find_all('script'):
                script_text = script.string
                if script_text and 'lat' in script_text.lower():
                    import re
                    lat_match = re.search(r'"lat":\s*([-\d.]+)', script_text)
                    lon_match = re.search(r'"lon":\s*([-\d.]+)', script_text)
                    if lat_match and lon_match:
                        spot['lat'] = float(lat_match.group(1))
                        spot['lon'] = float(lon_match.group(1))
                        break

            # Extract address
            address_div = soup.find('div', class_='address')
            if address_div:
                spot['address'] = address_div.get_text(strip=True)

            return spot

        except requests.exceptions.Timeout:
            return 'timeout'
        except Exception as e:
            return 'error'

    def worker(self, spot_ids: List[int]) -> List[Dict]:
        """Worker function to fetch multiple spots"""
        session = self.create_session()
        results = []

        for spot_id in spot_ids:
            spot = self.fetch_spot_by_id(spot_id, session)

            with self.stats_lock:
                if spot and isinstance(spot, dict):
                    self.found += 1
                    results.append(spot)
                elif spot is None:
                    self.not_found += 1
                else:  # timeout or error
                    self.errors += 1

        return results

def main():
    import argparse

    parser = argparse.ArgumentParser(description='Fetch missing spots by ID in parallel')
    parser.add_argument('-i', '--input', default='missing_ids.txt',
                        help='File with missing IDs')
    parser.add_argument('-o', '--output', default='calisthenics_spots.json',
                        help='Output JSON file')
    parser.add_argument('-w', '--workers', type=int, default=10,
                        help='Number of parallel workers (default: 10)')
    parser.add_argument('-d', '--delay', type=float, default=0.1,
                        help='Delay between requests per worker (default: 0.1)')
    parser.add_argument('--start', type=int, default=0,
                        help='Start from this index')
    parser.add_argument('--limit', type=int, default=None,
                        help='Only fetch this many spots')

    args = parser.parse_args()

    # Load existing data
    print(f"Loading existing data from {args.output}...")
    try:
        with open(args.output, 'r', encoding='utf-8') as f:
            all_spots = json.load(f)
        existing_ids = {s['id'] for s in all_spots}
        print(f"Loaded {len(all_spots)} existing spots")
    except FileNotFoundError:
        all_spots = []
        existing_ids = set()
        print("No existing data found")

    # Load missing IDs
    print(f"\nLoading missing IDs from {args.input}...")
    with open(args.input, 'r') as f:
        missing_ids = [int(line.strip()) for line in f if line.strip()]

    # Filter out existing
    missing_ids = [mid for mid in missing_ids if mid not in existing_ids]

    # Apply start and limit
    if args.start > 0:
        missing_ids = missing_ids[args.start:]
    if args.limit:
        missing_ids = missing_ids[:args.limit]

    print(f"Will fetch {len(missing_ids)} missing spots")
    print(f"Using {args.workers} parallel workers")
    print(f"Delay per worker: {args.delay}s")
    print(f"Effective rate: ~{args.workers / args.delay:.1f} req/sec")
    print()

    fetcher = ParallelSpotFetcher(delay=args.delay, workers=args.workers)

    # Split IDs into chunks for workers - smaller chunks = more frequent updates
    chunk_size = max(1, len(missing_ids) // (args.workers * 50))  # Create many small chunks
    chunks = [missing_ids[i:i + chunk_size] for i in range(0, len(missing_ids), chunk_size)]

    print(f"Split into {len(chunks)} chunks of ~{chunk_size} IDs each", flush=True)
    print("Starting parallel fetch...\n", flush=True)

    start_time = time.time()
    processed = 0

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(fetcher.worker, chunk): chunk for chunk in chunks}

        for future in as_completed(futures):
            results = future.result()
            # Only add spots that aren't already in our data (avoid duplicates)
            for spot in results:
                if spot['id'] not in existing_ids:
                    all_spots.append(spot)
                    existing_ids.add(spot['id'])
            processed += len(futures[future])

            # Progress update
            elapsed = time.time() - start_time
            rate = processed / elapsed if elapsed > 0 else 0
            remaining = len(missing_ids) - processed
            eta = remaining / rate if rate > 0 else 0

            print(f"Progress: {processed}/{len(missing_ids)} ({100*processed/len(missing_ids):.1f}%) | "
                  f"Found: {fetcher.found} | Not found: {fetcher.not_found} | Errors: {fetcher.errors} | "
                  f"Rate: {rate:.1f} spots/sec | ETA: {eta/60:.1f} min", flush=True)

            # Save progress periodically
            if processed % (chunk_size * 5) < chunk_size:
                all_spots.sort(key=lambda x: x['id'])
                with open(args.output, 'w', encoding='utf-8') as f:
                    json.dump(all_spots, f, indent=2, ensure_ascii=False)
                print(f"  ✓ Saved progress to {args.output}")

    # Final save
    all_spots.sort(key=lambda x: x['id'])
    print(f"\nSaving final results to {args.output}...")
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(all_spots, f, indent=2, ensure_ascii=False)

    elapsed = time.time() - start_time
    print(f"\n✓ Done in {elapsed/60:.1f} minutes!")
    print(f"  Found: {fetcher.found}")
    print(f"  Not found: {fetcher.not_found}")
    print(f"  Errors: {fetcher.errors}")
    print(f"  Total spots in file: {len(all_spots)}")
    print(f"  Average rate: {processed/elapsed:.1f} spots/sec")

if __name__ == '__main__':
    main()
