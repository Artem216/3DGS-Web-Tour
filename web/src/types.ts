export type TourStatus = "ready" | "failed" | "building" | string;

export interface TourMetrics {
  frames: number;
  registered_frames: number;
  sparse_points: number;
  gaussians: number;
}

export interface TourManifest {
  id: string;
  title: string;
  status: TourStatus;
  created_at: string;
  source: {
    type: "video";
    path: string;
  };
  assets: {
    scene?: string;
    settings?: string;
    poster?: string;
  };
  asset_urls: {
    scene?: string;
    settings?: string;
    poster?: string;
  };
  metrics: TourMetrics;
  error?: string;
}

export interface ViewerSettings {
  annotations?: Array<{
    title: string;
    text?: string;
    position: [number, number, number];
  }>;
}
