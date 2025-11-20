#!/usr/bin/env python3
"""
Offline Viewer for Calisthenics Parks Data
Search and browse workout spots without internet connection
"""

import json
import sys
from typing import List, Dict
import math


def load_spots(filename: str = 'calisthenics_spots.json') -> List[Dict]:
    """Load spots from JSON file"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: {filename} not found. Run calisthenics_scraper.py first.")
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"Error: {filename} is not valid JSON.")
        sys.exit(1)


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate distance between two coordinates using Haversine formula

    Returns:
        Distance in kilometers
    """
    R = 6371  # Earth's radius in km

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = (math.sin(delta_lat / 2) ** 2 +
         math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2)
    c = 2 * math.asin(math.sqrt(a))

    return R * c


def search_by_location(spots: List[Dict], lat: float, lon: float, radius_km: float = 10) -> List[Dict]:
    """Find spots within radius of given coordinates"""
    results = []
    for spot in spots:
        spot_lat = spot.get('lat')
        spot_lon = spot.get('lon')

        if spot_lat and spot_lon:
            distance = calculate_distance(lat, lon, spot_lat, spot_lon)
            if distance <= radius_km:
                spot_copy = spot.copy()
                spot_copy['distance_km'] = round(distance, 2)
                results.append(spot_copy)

    # Sort by distance
    results.sort(key=lambda x: x.get('distance_km', float('inf')))
    return results


def search_by_city(spots: List[Dict], city_name: str) -> List[Dict]:
    """Find spots in a specific city"""
    city_lower = city_name.lower()
    results = []

    for spot in spots:
        address = spot.get('address', '').lower()
        title = spot.get('title', '').lower()

        if city_lower in address or city_lower in title:
            results.append(spot)

    return results


def search_by_equipment(spots: List[Dict], equipment_name: str) -> List[Dict]:
    """Find spots with specific equipment"""
    equipment_lower = equipment_name.lower()
    results = []

    for spot in spots:
        details = spot.get('details', {})
        equipment_list = details.get('equipment', [])

        for eq in equipment_list:
            if equipment_lower in eq.lower():
                results.append(spot)
                break

    return results


def print_spot(spot: Dict, detailed: bool = False) -> None:
    """Print spot information"""
    print(f"\n{'=' * 80}")
    print(f"ID: {spot.get('id')}")
    print(f"Title: {spot.get('title', 'N/A')}")
    print(f"Address: {spot.get('address', 'N/A')}")

    if 'distance_km' in spot:
        print(f"Distance: {spot['distance_km']} km")

    print(f"Coordinates: {spot.get('lat')}, {spot.get('lon')}")

    if detailed and 'details' in spot:
        details = spot['details']

        # Equipment
        equipment = details.get('equipment', [])
        if equipment:
            print(f"\nEquipment:")
            for eq in equipment:
                print(f"  - {eq}")

        # Disciplines
        disciplines = details.get('disciplines', [])
        if disciplines:
            print(f"\nDisciplines: {', '.join(disciplines)}")

        # Features
        features = details.get('features', {})
        if features:
            print(f"\nFeatures:")
            for key, value in features.items():
                print(f"  - {key}: {value}")

        # Rating
        rating = details.get('rating')
        if rating:
            print(f"\nRating: {'⭐' * rating}")

        # Description
        description = details.get('description', '')
        if description:
            print(f"\nDescription:")
            # Truncate long descriptions
            if len(description) > 300:
                print(f"  {description[:300]}...")
            else:
                print(f"  {description}")

        # Images
        images = details.get('images', [])
        if images:
            print(f"\nImages: {len(images)} available")
            if len(images) <= 3:
                for img in images:
                    print(f"  - {img}")


def interactive_mode(spots: List[Dict]) -> None:
    """Interactive search mode"""
    print(f"\n{'=' * 80}")
    print("Calisthenics Parks Offline Viewer")
    print(f"{'=' * 80}")
    print(f"Loaded {len(spots)} spots")
    print("\nAvailable commands:")
    print("  1. Search by location (coordinates)")
    print("  2. Search by city name")
    print("  3. Search by equipment")
    print("  4. Show all spots")
    print("  5. View spot details by ID")
    print("  q. Quit")
    print()

    while True:
        choice = input("Enter command (1-5 or q): ").strip()

        if choice == 'q':
            print("Goodbye!")
            break

        elif choice == '1':
            try:
                lat = float(input("Enter latitude: ").strip())
                lon = float(input("Enter longitude: ").strip())
                radius = float(input("Enter radius in km (default 10): ").strip() or 10)

                results = search_by_location(spots, lat, lon, radius)
                print(f"\nFound {len(results)} spots within {radius} km:")

                for i, spot in enumerate(results[:20], 1):  # Show top 20
                    print(f"\n{i}. {spot.get('title', 'N/A')}")
                    print(f"   Distance: {spot.get('distance_km')} km")
                    print(f"   Address: {spot.get('address', 'N/A')}")

                if len(results) > 20:
                    print(f"\n... and {len(results) - 20} more")

            except ValueError:
                print("Invalid input. Please enter valid numbers.")

        elif choice == '2':
            city = input("Enter city name: ").strip()
            results = search_by_city(spots, city)

            print(f"\nFound {len(results)} spots in {city}:")
            for i, spot in enumerate(results[:20], 1):
                print(f"\n{i}. {spot.get('title', 'N/A')}")
                print(f"   ID: {spot.get('id')}")
                print(f"   Address: {spot.get('address', 'N/A')}")

            if len(results) > 20:
                print(f"\n... and {len(results) - 20} more")

        elif choice == '3':
            equipment = input("Enter equipment name (e.g., 'pull up bar'): ").strip()
            results = search_by_equipment(spots, equipment)

            print(f"\nFound {len(results)} spots with '{equipment}':")
            for i, spot in enumerate(results[:20], 1):
                print(f"\n{i}. {spot.get('title', 'N/A')}")
                print(f"   ID: {spot.get('id')}")
                print(f"   Address: {spot.get('address', 'N/A')}")

            if len(results) > 20:
                print(f"\n... and {len(results) - 20} more")

        elif choice == '4':
            print(f"\nShowing first 50 of {len(spots)} spots:")
            for i, spot in enumerate(spots[:50], 1):
                print(f"\n{i}. {spot.get('title', 'N/A')}")
                print(f"   ID: {spot.get('id')}")
                print(f"   Address: {spot.get('address', 'N/A')}")

            if len(spots) > 50:
                print(f"\n... and {len(spots) - 50} more")

        elif choice == '5':
            try:
                spot_id = int(input("Enter spot ID: ").strip())
                spot = next((s for s in spots if s.get('id') == spot_id), None)

                if spot:
                    print_spot(spot, detailed=True)
                else:
                    print(f"Spot with ID {spot_id} not found.")
            except ValueError:
                print("Invalid ID. Please enter a number.")

        else:
            print("Invalid command. Please try again.")

        print()


def main():
    import argparse

    parser = argparse.ArgumentParser(description='View and search calisthenics parks offline')
    parser.add_argument('-f', '--file', default='calisthenics_spots.json',
                        help='JSON file to load (default: calisthenics_spots.json)')
    parser.add_argument('--lat', type=float, help='Search by latitude')
    parser.add_argument('--lon', type=float, help='Search by longitude')
    parser.add_argument('--radius', type=float, default=10,
                        help='Search radius in km (default: 10)')
    parser.add_argument('--city', help='Search by city name')
    parser.add_argument('--equipment', help='Search by equipment type')
    parser.add_argument('--id', type=int, help='Show details for specific spot ID')

    args = parser.parse_args()

    spots = load_spots(args.file)

    # Non-interactive mode
    if args.lat and args.lon:
        results = search_by_location(spots, args.lat, args.lon, args.radius)
        print(f"Found {len(results)} spots within {args.radius} km:")
        for spot in results:
            print_spot(spot, detailed=True)

    elif args.city:
        results = search_by_city(spots, args.city)
        print(f"Found {len(results)} spots in {args.city}:")
        for spot in results:
            print_spot(spot, detailed=False)

    elif args.equipment:
        results = search_by_equipment(spots, args.equipment)
        print(f"Found {len(results)} spots with '{args.equipment}':")
        for spot in results:
            print_spot(spot, detailed=False)

    elif args.id:
        spot = next((s for s in spots if s.get('id') == args.id), None)
        if spot:
            print_spot(spot, detailed=True)
        else:
            print(f"Spot with ID {args.id} not found.")

    # Interactive mode
    else:
        interactive_mode(spots)


if __name__ == '__main__':
    main()
