#!/usr/bin/env python3
"""
Retry fetching images for spots that failed or timed out
"""

import requests
import json
import time
import re
from bs4 import BeautifulSoup
from typing import Dict, Optional, List
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

class ImageRetryFetcher:
    BASE_URL = "https://calisthenics-parks.com"

    def __init__(self, delay: float = 0.3, workers: int = 3):
        self.delay = delay
        self.workers = workers
        self.stats_lock = threading.Lock()
        self.found = 0
        self.still_failed = 0
        self.no_images = 0

    def create_session(self):
        """Create a new session for each worker thread"""
        session = requests.Session()
        session.headers.update({
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        })
        try:
            session.get(self.BASE_URL, timeout=10)
        except:
            pass
        return session

    def extract_images(self, spot_id: int, session: requests.Session) -> Optional[List[str]]:
        """Extract image URLs from a spot page"""
        url = f"{self.BASE_URL}/spots/{spot_id}"

        try:
            time.sleep(self.delay)
            response = session.get(url, timeout=15)  # Longer timeout for retry

            if response.status_code == 404:
                return None

            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # Find the links div
            links_div = soup.find('div', id='links')
            if not links_div:
                return []

            images = []

            # Extract all image URLs from <a> tags with href ending in jpg/jpeg/png
            for a_tag in links_div.find_all('a', href=True):
                href = a_tag['href']

                # Skip YouTube videos
                if 'youtube.com' in href or 'data-youtube' in str(a_tag):
                    continue

                # Check if it's an image URL
                if re.search(r'\.(jpg|jpeg|png|gif)(_\d+)?$', href, re.IGNORECASE):
                    # Normalize URL (add https: if needed)
                    if href.startswith('//'):
                        href = 'https:' + href
                    elif not href.startswith('http'):
                        href = self.BASE_URL + href

                    images.append(href)

            # Remove duplicates while preserving order
            seen = set()
            unique_images = []
            for img in images:
                if img not in seen:
                    seen.add(img)
                    unique_images.append(img)

            return unique_images

        except requests.exceptions.Timeout:
            return 'timeout'
        except Exception as e:
            return 'error'

    def worker(self, spots: List[Dict]) -> List[Dict]:
        """Worker function to retry fetching images for multiple spots"""
        session = self.create_session()
        results = []

        for spot in spots:
            images = self.extract_images(spot['id'], session)

            with self.stats_lock:
                if images and isinstance(images, list) and len(images) > 0:
                    self.found += 1
                    # Add images to details
                    if 'details' not in spot:
                        spot['details'] = {}
                    spot['details']['images'] = images
                    results.append(spot)
                elif images == []:
                    # No images found but page exists
                    self.no_images += 1
                    results.append(spot)
                else:  # timeout, error, or None
                    self.still_failed += 1
                    results.append(spot)  # Keep original

        return results

def main():
    import argparse

    parser = argparse.ArgumentParser(description='Retry fetching images for spots that failed')
    parser.add_argument('-i', '--input', default='calisthenics_spots_with_images.json',
                        help='Input JSON file')
    parser.add_argument('-o', '--output', default='calisthenics_spots_with_images.json',
                        help='Output JSON file')
    parser.add_argument('-w', '--workers', type=int, default=3,
                        help='Number of parallel workers (default: 3, conservative)')
    parser.add_argument('-d', '--delay', type=float, default=0.3,
                        help='Delay between requests per worker (default: 0.3)')
    parser.add_argument('--backup', action='store_true',
                        help='Create backup before modifying')
    parser.add_argument('--batch-size', type=int, default=100,
                        help='Save progress every N spots (default: 100)')

    args = parser.parse_args()

    # Load data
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
        backup_file = f"{args.input}.retry_backup"
        print(f"Creating backup: {backup_file}")
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(all_spots, f, indent=2, ensure_ascii=False)

    # Find spots without images (likely failed during first run)
    spots_without_images = [
        s for s in all_spots
        if not s.get('details', {}).get('images')
    ]

    print(f"\nFound {len(spots_without_images)} spots without images to retry")

    if not spots_without_images:
        print("Nothing to retry!")
        return

    print(f"Using {args.workers} parallel workers (conservative)")
    print(f"Delay per worker: {args.delay}s (longer timeout: 15s)")
    print(f"Batch save every: {args.batch_size} spots")
    print()

    fetcher = ImageRetryFetcher(delay=args.delay, workers=args.workers)

    # Split into chunks
    chunk_size = max(1, min(20, len(spots_without_images) // (args.workers * 5)))
    chunks = [spots_without_images[i:i + chunk_size] for i in range(0, len(spots_without_images), chunk_size)]

    print(f"Split into {len(chunks)} chunks of ~{chunk_size} spots each")
    print("Starting retry...\n", flush=True)

    start_time = time.time()
    processed = 0
    updated_spots = {}

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(fetcher.worker, chunk): chunk for chunk in chunks}

        for future in as_completed(futures):
            results = future.result()

            # Update spots with image data
            for updated_spot in results:
                updated_spots[updated_spot['id']] = updated_spot

            processed += len(futures[future])

            # Progress update
            elapsed = time.time() - start_time
            rate = processed / elapsed if elapsed > 0 else 0
            remaining = len(spots_without_images) - processed
            eta = remaining / rate if rate > 0 else 0

            print(f"Progress: {processed}/{len(spots_without_images)} ({100*processed/len(spots_without_images):.1f}%) | "
                  f"Found: {fetcher.found} | No images: {fetcher.no_images} | Still failed: {fetcher.still_failed} | "
                  f"Rate: {rate:.1f} spots/sec | ETA: {eta/60:.1f} min", flush=True)

            # Save progress periodically
            if processed % args.batch_size < chunk_size or processed == len(spots_without_images):
                # Merge updated spots back into all_spots
                result_spots = []
                for spot in all_spots:
                    if spot['id'] in updated_spots:
                        result_spots.append(updated_spots[spot['id']])
                    else:
                        result_spots.append(spot)

                result_spots.sort(key=lambda x: x['id'])

                with open(args.output, 'w', encoding='utf-8') as f:
                    json.dump(result_spots, f, indent=2, ensure_ascii=False)
                print(f"  ✓ Saved progress to {args.output}", flush=True)

    # Final merge and save
    result_spots = []
    for spot in all_spots:
        if spot['id'] in updated_spots:
            result_spots.append(updated_spots[spot['id']])
        else:
            result_spots.append(spot)

    result_spots.sort(key=lambda x: x['id'])

    print(f"\nSaving final results to {args.output}...")
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(result_spots, f, indent=2, ensure_ascii=False)

    elapsed = time.time() - start_time

    # Stats
    spots_with_images = len([s for s in result_spots if s.get('details', {}).get('images')])
    total_images = sum(len(s.get('details', {}).get('images', [])) for s in result_spots)

    print(f"\n✓ Retry complete in {elapsed/60:.1f} minutes!")
    print(f"  Images found on retry: {fetcher.found}")
    print(f"  No images on page: {fetcher.no_images}")
    print(f"  Still failed: {fetcher.still_failed}")
    print(f"  Total spots in file: {len(result_spots)}")
    print(f"  Total spots with images: {spots_with_images} ({100*spots_with_images/len(result_spots):.1f}%)")
    print(f"  Total images: {total_images}")
    print(f"  Average rate: {processed/elapsed:.1f} spots/sec")

if __name__ == '__main__':
    main()
