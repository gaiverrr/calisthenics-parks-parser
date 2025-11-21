/**
 * TypeScript types for Calisthenics Parks dataset
 * Generated from https://calisthenics-parks.com data
 */

/**
 * Individual workout spot/park
 */
export interface CalisthenicsSpot {
  /** Unique spot identifier */
  id: number;

  /** Internal name */
  name: string | null;

  /** Display title */
  title: string | null;

  /** Latitude coordinate */
  lat: number | null;

  /** Longitude coordinate */
  lon: number | null;

  /** Full address */
  address: string | null;

  /** Additional details (optional) */
  details?: {
    /** Array of image URLs */
    images?: string[];
  };
}

/**
 * Dataset metadata
 */
export interface DatasetMetadata {
  /** Total number of spots in dataset */
  total_spots: number;

  /** Number of spots with GPS coordinates */
  spots_with_coordinates: number;

  /** Number of spots with address */
  spots_with_address: number;

  /** Number of spots with images */
  spots_with_images: number;

  /** Total number of image URLs */
  total_image_urls: number;

  /** ID range in dataset */
  id_range: {
    min: number;
    max: number;
  };

  /** ISO timestamp of when dataset was generated */
  generated_at: string;

  /** Source URL */
  source: string;
}

/**
 * Complete dataset with metadata (calisthenics_parks_final.json)
 */
export interface CalisthenicsParksDataset {
  /** Dataset metadata and statistics */
  metadata: DatasetMetadata;

  /** Array of workout spots */
  spots: CalisthenicsSpot[];
}

/**
 * Spots-only dataset (calisthenics_parks_spots.json)
 * This is just an array of spots without metadata wrapper
 */
export type CalisthenicsSpotsList = CalisthenicsSpot[];

/**
 * Type guard to check if a spot has images
 */
export function hasImages(spot: CalisthenicsSpot): spot is CalisthenicsSpot & {
  details: { images: string[] };
} {
  return !!(spot.details?.images && spot.details.images.length > 0);
}

/**
 * Type guard to check if a spot has coordinates
 */
export function hasCoordinates(spot: CalisthenicsSpot): spot is CalisthenicsSpot & {
  lat: number;
  lon: number;
} {
  return spot.lat !== null && spot.lon !== null;
}

/**
 * Type guard to check if a spot has address
 */
export function hasAddress(spot: CalisthenicsSpot): spot is CalisthenicsSpot & {
  address: string;
} {
  return spot.address !== null && spot.address.length > 0;
}
