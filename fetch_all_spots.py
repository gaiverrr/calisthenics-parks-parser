#!/usr/bin/env python3
"""
Fetch ALL spots from the API using order=id to get complete data
Much more reliable than scraping individual pages
"""

import requests
import json
import time
import sys

class AllSpotsFetcher:
    BASE_URL = "https://calisthenics-parks.com"

    def __init__(self, delay: float = 0.5):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'accept': 'application/json',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'x-requested-with': 'XMLHttpRequest'
        })
        # Initialize session
        try:
            self.session.get(self.BASE_URL, timeout=10)
            print("Session initialized")
        except Exception as e:
            print(f"Warning: Could not initialize session: {e}")

    def fetch_all_spots(self, limit=100):
        """Fetch all spots using the list API with page-based pagination"""
        all_spots = []
        page = 1

        print(f"Fetching spots from API (limit={limit} per page)...")
        print()

        while True:
            url = f"{self.BASE_URL}/spots?order=id&sort=asc&limit={limit}&page={page}"

            try:
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                data = response.json()

                if 'data' not in data or not data['data']:
                    print(f"\nNo more spots found at page {page}")
                    break

                spots = data['data']

                # Remove HTML field to save space and keep only what we need
                for spot in spots:
                    if 'html' in spot:
                        del spot['html']

                all_spots.extend(spots)

                print(f"Page {page}: Fetched {len(spots)} spots | Total: {len(all_spots)} spots", flush=True)

                # If we got fewer spots than the limit, we've reached the end
                if len(spots) < limit:
                    print(f"\nReached end of data (got {len(spots)} < {limit})")
                    break

                page += 1
                time.sleep(self.delay)

            except requests.exceptions.Timeout:
                print(f"\nTimeout at page {page}, retrying...")
                time.sleep(2)
                continue
            except Exception as e:
                print(f"\nError at page {page}: {e}")
                print(f"Continuing with {len(all_spots)} spots collected so far...")
                break

        return all_spots

def main():
    import argparse

    parser = argparse.ArgumentParser(description='Fetch all spots from the API')
    parser.add_argument('-o', '--output', default='calisthenics_spots_complete.json',
                        help='Output JSON file (default: calisthenics_spots_complete.json)')
    parser.add_argument('-d', '--delay', type=float, default=0.5,
                        help='Delay between requests (default: 0.5)')
    parser.add_argument('--limit', type=int, default=100,
                        help='Spots per request (default: 100)')
    parser.add_argument('--merge', type=str, default=None,
                        help='Merge with existing file (e.g., calisthenics_spots.json)')
    parser.add_argument('--backup', action='store_true',
                        help='Create backup before modifying')

    args = parser.parse_args()

    fetcher = AllSpotsFetcher(delay=args.delay)

    start_time = time.time()
    all_spots = fetcher.fetch_all_spots(limit=args.limit)

    if not all_spots:
        print("No spots fetched!")
        return

    print(f"\n✓ Fetched {len(all_spots)} spots in {time.time() - start_time:.1f} seconds")

    # Merge with existing data if requested
    if args.merge:
        try:
            print(f"\nMerging with existing data from {args.merge}...")
            with open(args.merge, 'r', encoding='utf-8') as f:
                existing_spots = json.load(f)

            # Create a map of existing spots by ID
            existing_map = {s['id']: s for s in existing_spots}

            # Merge: prioritize API data for basic fields, keep any existing details
            merged_spots = {}
            for spot in all_spots:
                spot_id = spot['id']
                if spot_id in existing_map:
                    # Merge: use API data but keep any existing 'details' field
                    merged = spot.copy()
                    if 'details' in existing_map[spot_id]:
                        merged['details'] = existing_map[spot_id]['details']
                    merged_spots[spot_id] = merged
                else:
                    merged_spots[spot_id] = spot

            # Add any spots from existing that weren't in API
            for existing_spot in existing_spots:
                if existing_spot['id'] not in merged_spots:
                    merged_spots[existing_spot['id']] = existing_spot

            all_spots = list(merged_spots.values())
            print(f"Merged result: {len(all_spots)} total spots")
        except FileNotFoundError:
            print(f"Warning: Merge file {args.merge} not found, using API data only")

    # Sort by ID
    all_spots.sort(key=lambda x: x['id'])

    # Create backup if requested
    if args.backup and args.merge:
        import os
        if os.path.exists(args.merge):
            backup_file = f"{args.merge}.backup"
            print(f"Creating backup: {backup_file}")
            with open(backup_file, 'w', encoding='utf-8') as f:
                with open(args.merge, 'r', encoding='utf-8') as src:
                    f.write(src.read())

    # Save
    print(f"\nSaving to {args.output}...")
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(all_spots, f, indent=2, ensure_ascii=False)

    # Stats
    with_coords = len([s for s in all_spots if s.get('lat') and s.get('lon')])
    with_address = len([s for s in all_spots if s.get('address')])
    with_details = len([s for s in all_spots if s.get('details')])

    print(f"\n✓ Done!")
    print(f"  Total spots: {len(all_spots)}")
    print(f"  With coordinates: {with_coords} ({100*with_coords/len(all_spots):.1f}%)")
    print(f"  With address: {with_address} ({100*with_address/len(all_spots):.1f}%)")
    print(f"  With details: {with_details} ({100*with_details/len(all_spots):.1f}%)")
    print(f"  ID range: {min(s['id'] for s in all_spots)} - {max(s['id'] for s in all_spots)}")

if __name__ == '__main__':
    main()
