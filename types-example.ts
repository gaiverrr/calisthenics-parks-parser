/**
 * Example usage of Calisthenics Parks types
 */

import type {
  CalisthenicsSpot,
  CalisthenicsParksDataset,
  CalisthenicsSpotsList,
} from './types';
import { hasImages, hasCoordinates, hasAddress } from './types';

// Example 1: Loading the complete dataset with metadata
async function loadFullDataset(): Promise<CalisthenicsParksDataset> {
  const response = await fetch('./calisthenics_parks_final.json');
  const data: CalisthenicsParksDataset = await response.json();

  console.log(`Loaded ${data.metadata.total_spots} spots`);
  console.log(`Generated at: ${data.metadata.generated_at}`);

  return data;
}

// Example 2: Loading spots-only dataset
async function loadSpotsList(): Promise<CalisthenicsSpotsList> {
  const response = await fetch('./calisthenics_parks_spots.json');
  const spots: CalisthenicsSpotsList = await response.json();

  console.log(`Loaded ${spots.length} spots`);

  return spots;
}

// Example 3: Filter spots with images
function getSpotsWithImages(spots: CalisthenicsSpot[]): CalisthenicsSpot[] {
  return spots.filter(hasImages);
}

// Example 4: Find spots near coordinates
function findNearbySpots(
  spots: CalisthenicsSpot[],
  targetLat: number,
  targetLon: number,
  radiusKm: number
): CalisthenicsSpot[] {
  return spots.filter(spot => {
    if (!hasCoordinates(spot)) return false;

    const distance = calculateDistance(
      targetLat,
      targetLon,
      spot.lat,
      spot.lon
    );

    return distance <= radiusKm;
  });
}

// Example 5: Get spot with most images
function getSpotWithMostImages(spots: CalisthenicsSpot[]): CalisthenicsSpot | null {
  const spotsWithImages = spots.filter(hasImages);

  if (spotsWithImages.length === 0) return null;

  return spotsWithImages.reduce((max, spot) =>
    (spot.details.images.length > max.details.images.length) ? spot : max
  );
}

// Example 6: Group spots by country (from address)
function groupByCountry(spots: CalisthenicsSpot[]): Map<string, CalisthenicsSpot[]> {
  const groups = new Map<string, CalisthenicsSpot[]>();

  spots.forEach(spot => {
    if (!hasAddress(spot)) return;

    // Extract country from address (last part after last comma)
    const parts = spot.address.split(',');
    const country = parts[parts.length - 1].trim();

    if (!groups.has(country)) {
      groups.set(country, []);
    }
    groups.get(country)!.push(spot);
  });

  return groups;
}

// Helper: Calculate distance between two coordinates (Haversine formula)
function calculateDistance(
  lat1: number,
  lon1: number,
  lat2: number,
  lon2: number
): number {
  const R = 6371; // Earth's radius in km
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);

  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(toRad(lat1)) *
    Math.cos(toRad(lat2)) *
    Math.sin(dLon / 2) *
    Math.sin(dLon / 2);

  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c;
}

function toRad(degrees: number): number {
  return degrees * (Math.PI / 180);
}

// Example usage
async function main() {
  // Load spots
  const spots = await loadSpotsList();

  // Find spots near Berlin (52.52°N, 13.40°E) within 10km
  const nearbySpots = findNearbySpots(spots, 52.52, 13.40, 10);
  console.log(`Found ${nearbySpots.length} spots near Berlin`);

  // Get spots with images
  const spotsWithImages = getSpotsWithImages(spots);
  console.log(`${spotsWithImages.length} spots have images`);

  // Find spot with most images
  const topSpot = getSpotWithMostImages(spots);
  if (topSpot && hasImages(topSpot)) {
    console.log(`Top spot: ${topSpot.title} with ${topSpot.details.images.length} images`);
  }

  // Group by country
  const byCountry = groupByCountry(spots);
  console.log(`Spots in ${byCountry.size} countries`);
}
