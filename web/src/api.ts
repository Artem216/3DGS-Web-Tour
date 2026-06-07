import type { TourManifest, ViewerSettings } from "./types";

export async function fetchTours(): Promise<TourManifest[]> {
  const response = await fetch("/api/tours");
  if (!response.ok) {
    throw new Error(`Failed to load tours: ${response.status}`);
  }
  return response.json();
}

export async function fetchSettings(url: string): Promise<ViewerSettings> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Failed to load settings: ${response.status}`);
  }
  return response.json();
}
