/**
 * The /furniture gallery's tabs, in display order. These are the `category:` values in
 * `_furniture/gallery.yml` and the URL hashes (`/furniture#shelving`).
 * Keep in sync with FURNITURE_CATEGORIES in _tools/add_media.py.
 */
export const furnitureCategories = [
    "tables-and-seating",
    "shelving",
    "cabinetry",
    "trim",
    "not-furniture",
] as const;

export type FurnitureCategory = (typeof furnitureCategories)[number];

/**
 * Tab text, where it differs from the category itself
 */
const furnitureCategoryLabels: Partial<Record<FurnitureCategory, string>> = {
    "tables-and-seating": "tables & seating",
};

export function getFurnitureCategoryLabel(category: FurnitureCategory): string {
    return furnitureCategoryLabels[category] ?? category;
}

/**
 * One photo in the gallery, parsed from `_furniture/gallery.yml`
 */
export interface FurniturePhoto {
    /** The full-size photo on the media host */
    url: string;
    /** Pixel size of the full-size photo, so the layout doesn't jump while loading */
    width: number;
    height: number;
    category: FurnitureCategory;
    caption?: string;
    /** Shown full width at the top of its category */
    featured: boolean;
}
