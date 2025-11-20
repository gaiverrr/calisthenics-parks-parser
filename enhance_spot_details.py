#!/usr/bin/env python3
"""
Enhance spots with detailed information from individual spot pages
Fetches lat, lon, address, name, and other details from spot pages
"""

import requests
import json
import time
import sys
from bs4 import BeautifulSoup
from typing import Dict, Optional, List
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import re

class SpotEnhancer:
    BASE_URL = "https://calisthenics-parks.com"

    def __init__(self, delay: float = 0.2, workers: int = 5):
        self.delay = delay
        self.workers = workers
        self.stats_lock = threading.Lock()
        self.enhanced = 0
        self.failed = 0
        self.skipped = 0

    def create_session(self):
        """Create a new session for each worker thread"""
        session = requests.Session()
        session.headers.update({
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        })
        # Initialize session
        try:
            session.get(self.BASE_URL, timeout=10)
        except:
            pass
        return session

    def enhance_spot(self, spot: Dict, session: requests.Session) -> Optional[Dict]:
        """Fetch detailed information for a spot from its page"""
        spot_id = spot['id']
        url = f"{self.BASE_URL}/spots/{spot_id}"

        try:
            time.sleep(self.delay)  # Rate limiting
            response = session.get(url, timeout=10)

            if response.status_code == 404:
                return None

            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            enhanced = spot.copy()

            # Extract title if missing
            if not enhanced.get('title'):
                title_elem = soup.find('h1')
                if title_elem:
                    enhanced['title'] = title_elem.get_text(strip=True)

            # Extract coordinates and other data from scripts
            for script in soup.find_all('script'):
                script_text = script.string
                if script_text and 'lat' in script_text.lower():
                    # Extract latitude
                    lat_match = re.search(r'"lat":\s*([-\d.]+)', script_text)
                    if lat_match and not enhanced.get('lat'):
                        enhanced['lat'] = float(lat_match.group(1))

                    # Extract longitude
                    lon_match = re.search(r'"lon":\s*([-\d.]+)', script_text)
                    if lon_match and not enhanced.get('lon'):
                        enhanced['lon'] = float(lon_match.group(1))

                    # Extract name
                    name_match = re.search(r'"name":\s*"([^"]*)"', script_text)
                    if name_match and not enhanced.get('name'):
                        name = name_match.group(1)
                        enhanced['name'] = name if name else None

                    break

            # Extract address
            if not enhanced.get('address'):
                address_div = soup.find('div', class_='address')
                if address_div:
                    enhanced['address'] = address_div.get_text(strip=True)

            # Extract rating if available
            rating_elem = soup.find('span', class_='rating-value')
            if rating_elem and not enhanced.get('details'):
                try:
                    rating = float(rating_elem.get_text(strip=True))
                    if 'details' not in enhanced:
                        enhanced['details'] = {}
                    enhanced['details']['rating'] = rating
                except:
                    pass

            # Extract images
            image_elements = soup.find_all('img', class_='spot-image')
            if image_elements and not enhanced.get('details'):
                images = []
                for img in image_elements:
                    src = img.get('src')
                    if src and src.startswith('http'):
                        images.append(src)
                if images:
                    if 'details' not in enhanced:
                        enhanced['details'] = {}
                    enhanced['details']['images'] = images

            return enhanced

        except requests.exceptions.Timeout:
            return 'timeout'
        except Exception as e:
            return 'error'

    def worker(self, spots: List[Dict]) -> List[Dict]:
        """Worker function to enhance multiple spots"""
        session = self.create_session()
        results = []

        for spot in spots:
            enhanced = self.enhance_spot(spot, session)

            with self.stats_lock:
                if enhanced and isinstance(enhanced, dict):
                    self.enhanced += 1
                    results.append(enhanced)
                elif enhanced is None:
                    # Spot not found (404)
                    self.skipped += 1
                    results.append(spot)  # Keep original
                else:  # timeout or error
                    self.failed += 1
                    results.append(spot)  # Keep original

        return results

def main():
    import argparse

    parser = argparse.ArgumentParser(description='Enhance spots with detailed information')
    parser.add_argument('-i', '--input', default='calisthenics_spots.json',
                        help='Input JSON file')
    parser.add_argument('-o', '--output', default='calisthenics_spots_enhanced.json',
                        help='Output JSON file')
    parser.add_argument('-w', '--workers', type=int, default=5,
                        help='Number of parallel workers (default: 5)')
    parser.add_argument('-d', '--delay', type=float, default=0.2,
                        help='Delay between requests per worker (default: 0.2)')
    parser.add_argument('--only-missing', action='store_true',
                        help='Only enhance spots missing lat/lon')
    parser.add_argument('--backup', action='store_true',
                        help='Create backup before modifying')

    args = parser.parse_args()

    # Load existing data
    print(f"Loading data from {args.input}...")
    try:
        with open(args.input, 'r', encoding='utf-8') as f:
            all_spots = json.load(f)
        print(f"Loaded {len(all_spots)} spots")
    except FileNotFoundError:
        print(f"Error: File {args.input} not found")
        return

    # Create backup if requested
    if args.backup:
        backup_file = f"{args.input}.backup"
        print(f"Creating backup: {backup_file}")
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(all_spots, f, indent=2, ensure_ascii=False)

    # Filter spots that need enhancement
    if args.only_missing:
        spots_to_enhance = [s for s in all_spots if not s.get('lat') or not s.get('lon')]
        print(f"\nFound {len(spots_to_enhance)} spots missing lat/lon")
    else:
        spots_to_enhance = all_spots
        print(f"\nWill enhance all {len(spots_to_enhance)} spots")

    if not spots_to_enhance:
        print("Nothing to enhance!")
        return

    print(f"Using {args.workers} parallel workers")
    print(f"Delay per worker: {args.delay}s")
    print(f"Effective rate: ~{args.workers / args.delay:.1f} req/sec")
    print()

    enhancer = SpotEnhancer(delay=args.delay, workers=args.workers)

    # Split spots into chunks for workers - small chunks for frequent updates
    chunk_size = max(1, min(20, len(spots_to_enhance) // (args.workers * 10)))  # Max 20 per chunk
    chunks = [spots_to_enhance[i:i + chunk_size] for i in range(0, len(spots_to_enhance), chunk_size)]

    print(f"Split into {len(chunks)} chunks of ~{chunk_size} spots each")
    print("Starting enhancement...\n", flush=True)

    start_time = time.time()
    processed = 0
    enhanced_spots = {}

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(enhancer.worker, chunk): chunk for chunk in chunks}

        for future in as_completed(futures):
            results = future.result()

            # Update spots with enhanced data
            for enhanced_spot in results:
                enhanced_spots[enhanced_spot['id']] = enhanced_spot

            processed += len(futures[future])

            # Progress update
            elapsed = time.time() - start_time
            rate = processed / elapsed if elapsed > 0 else 0
            remaining = len(spots_to_enhance) - processed
            eta = remaining / rate if rate > 0 else 0

            print(f"Progress: {processed}/{len(spots_to_enhance)} ({100*processed/len(spots_to_enhance):.1f}%) | "
                  f"Enhanced: {enhancer.enhanced} | Failed: {enhancer.failed} | Skipped: {enhancer.skipped} | "
                  f"Rate: {rate:.1f} spots/sec | ETA: {eta/60:.1f} min", flush=True)

            # Save progress periodically
            if processed % (chunk_size * 5) < chunk_size:
                # Merge enhanced data back into all_spots
                result_spots = []
                for spot in all_spots:
                    if spot['id'] in enhanced_spots:
                        result_spots.append(enhanced_spots[spot['id']])
                    else:
                        result_spots.append(spot)

                result_spots.sort(key=lambda x: x['id'])

                with open(args.output, 'w', encoding='utf-8') as f:
                    json.dump(result_spots, f, indent=2, ensure_ascii=False)
                print(f"  ✓ Saved progress to {args.output}", flush=True)

    # Final merge and save
    result_spots = []
    for spot in all_spots:
        if spot['id'] in enhanced_spots:
            result_spots.append(enhanced_spots[spot['id']])
        else:
            result_spots.append(spot)

    result_spots.sort(key=lambda x: x['id'])

    print(f"\nSaving final results to {args.output}...")
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(result_spots, f, indent=2, ensure_ascii=False)

    elapsed = time.time() - start_time

    # Count improvements
    spots_with_coords = len([s for s in result_spots if s.get('lat') and s.get('lon')])
    spots_with_address = len([s for s in result_spots if s.get('address')])

    print(f"\n✓ Done in {elapsed/60:.1f} minutes!")
    print(f"  Enhanced: {enhancer.enhanced}")
    print(f"  Failed: {enhancer.failed}")
    print(f"  Skipped: {enhancer.skipped}")
    print(f"  Total spots in file: {len(result_spots)}")
    print(f"  Spots with coordinates: {spots_with_coords} ({100*spots_with_coords/len(result_spots):.1f}%)")
    print(f"  Spots with address: {spots_with_address} ({100*spots_with_address/len(result_spots):.1f}%)")
    print(f"  Average rate: {processed/elapsed:.1f} spots/sec")

if __name__ == '__main__':
    main()
