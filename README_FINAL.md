# Calisthenics Parks Dataset

Complete dataset of outdoor workout spots from https://calisthenics-parks.com

## Dataset Files

### Main Data Files

- **calisthenics_parks_final.json** (12M)
  - Complete dataset with metadata wrapper
  - Includes statistics and generation timestamp
  - Best for applications that need metadata

- **calisthenics_parks_spots.json** (12M)
  - Spots array only (no metadata wrapper)
  - Direct access to spots data
  - Best for most use cases

- **calisthenics_parks_sample.json** (65K)
  - Sample of 100 spots for testing
  - Perfect for development and testing

## TypeScript Support

### Types

TypeScript type definitions are provided in `types.ts`:

```typescript
import type { CalisthenicsSpot, CalisthenicsParksDataset } from './types';
import { hasImages, hasCoordinates } from './types';
```

### Example Usage

See `types-example.ts` for complete usage examples including:
- Loading datasets
- Filtering spots with images
- Finding nearby spots
- Grouping by country

## Dataset Statistics

- **Total spots**: 26,977
- **With coordinates**: 26,568 (98.5%)
- **With address**: 26,559 (98.5%)
- **With images**: 17,989 (66.7%)
- **Total image URLs**: 37,086
- **Average images per spot**: 2.1
- **ID range**: 83 - 32,159
- **Generated**: 2025-11-21

## Data Structure

Each spot contains:

```typescript
{
  id: number;                    // Unique spot identifier
  name: string | null;           // Internal name
  title: string | null;          // Display title
  lat: number | null;            // Latitude coordinate
  lon: number | null;            // Longitude coordinate
  address: string | null;        // Full address
  details?: {                    // Optional details
    images?: string[];           // Array of image URLs
  }
}
```

## Scripts

### Data Collection Scripts

- **fetch_all_spots.py** - Fetches all spots from API (complete)
- **fetch_images.py** - Extracts image URLs from spot pages
- **retry_failed_images.py** - Retries failed image extractions

### Usage

```bash
# Fetch all spots (if you need to update data)
python3 fetch_all_spots.py -o output.json

# Fetch images for spots
python3 fetch_images.py -i input.json -o output.json --backup

# Retry failed images
python3 retry_failed_images.py --backup --batch-size 100
```

## Example: Finding Nearby Spots

```typescript
import type { CalisthenicsSpotsList } from './types';
import { hasCoordinates } from './types';

// Load spots
const spots: CalisthenicsSpotsList = await fetch('./calisthenics_parks_spots.json')
  .then(r => r.json());

// Find spots near Berlin (52.52°N, 13.40°E) within 10km
const nearbySpots = spots.filter(spot => {
  if (!hasCoordinates(spot)) return false;

  const distance = calculateDistance(52.52, 13.40, spot.lat, spot.lon);
  return distance <= 10;
});

console.log(`Found ${nearbySpots.length} spots near Berlin`);
```

## License

Data scraped from https://calisthenics-parks.com for personal offline use.

## Notes

- Image URLs are provided as strings (not downloaded)
- Some spots may not have images (66.7% coverage)
- Coordinates and addresses are available for 98.5% of spots
- Dataset is sorted by ID
- 70 spots failed during image extraction (0.7% failure rate)
