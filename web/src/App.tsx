import { AlertTriangle, Compass, FileJson, Gauge, RefreshCw, Video } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { fetchSettings, fetchTours } from "./api";
import type { TourManifest, ViewerSettings } from "./types";

export default function App() {
  const [tours, setTours] = useState<TourManifest[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [settings, setSettings] = useState<ViewerSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [viewerNonce, setViewerNonce] = useState(0);

  async function loadTours() {
    setLoading(true);
    setError(null);
    try {
      const nextTours = await fetchTours();
      setTours(nextTours);
      setSelectedId((current) => current ?? nextTours[0]?.id ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load tours");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadTours();
  }, []);

  const selected = useMemo(
    () => tours.find((tour) => tour.id === selectedId) ?? tours[0] ?? null,
    [selectedId, tours]
  );

  useEffect(() => {
    setSettings(null);
    if (!selected?.asset_urls.settings) {
      return;
    }
    void fetchSettings(selected.asset_urls.settings)
      .then(setSettings)
      .catch(() => setSettings(null));
  }, [selected]);

  const viewerUrl = useMemo(() => {
    if (!selected?.asset_urls.scene || !selected.asset_urls.settings || selected.status !== "ready") {
      return null;
    }
    const params = new URLSearchParams({
      content: selected.asset_urls.scene,
      settings: selected.asset_urls.settings
    });
    if (selected.asset_urls.poster) {
      params.set("poster", selected.asset_urls.poster);
    }
    return `/supersplat/index.html?${params.toString()}&nonce=${viewerNonce}`;
  }, [selected, viewerNonce]);

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand-row">
          <Compass size={22} aria-hidden="true" />
          <div>
            <h1>3DGS Tour</h1>
            <p>{tours.length} tours</p>
          </div>
        </div>

        <button className="icon-button refresh-button" type="button" onClick={() => void loadTours()}>
          <RefreshCw size={16} aria-hidden="true" />
          <span>Refresh</span>
        </button>

        <div className="tour-list" aria-label="Tours">
          {tours.map((tour) => (
            <button
              key={tour.id}
              className={`tour-row ${tour.id === selected?.id ? "active" : ""}`}
              type="button"
              onClick={() => setSelectedId(tour.id)}
            >
              <Video size={17} aria-hidden="true" />
              <span className="tour-name">{tour.title}</span>
              <StatusBadge status={tour.status} />
            </button>
          ))}
        </div>

        {!loading && tours.length === 0 ? (
          <div className="empty-state">No tour manifests found in storage.</div>
        ) : null}
      </aside>

      <section className="workspace">
        {error ? <ErrorBanner message={error} /> : null}
        {selected ? (
          <>
            <header className="tour-header">
              <div>
                <h2>{selected.title}</h2>
                <p>{selected.id}</p>
              </div>
              <div className="header-actions">
                <a className="icon-button link-button" href={selected.asset_urls.settings ?? "#"}>
                  <FileJson size={16} aria-hidden="true" />
                  <span>Settings</span>
                </a>
                <button
                  className="icon-button"
                  type="button"
                  onClick={() => setViewerNonce((value) => value + 1)}
                >
                  <RefreshCw size={16} aria-hidden="true" />
                  <span>Reload</span>
                </button>
              </div>
            </header>

            <MetricStrip tour={selected} />

            <div className="content-grid">
              <section className="viewer-panel" aria-label="3D viewer">
                {viewerUrl ? (
                  <iframe key={viewerUrl} title={selected.title} src={viewerUrl} allow="fullscreen; xr-spatial-tracking" />
                ) : (
                  <div className="viewer-placeholder">
                    <AlertTriangle size={24} aria-hidden="true" />
                    <span>{selected.error ?? `Tour status: ${selected.status}`}</span>
                  </div>
                )}
              </section>

              <aside className="details-panel">
                <h3>Waypoints</h3>
                <div className="waypoint-list">
                  {settings?.annotations?.length ? (
                    settings.annotations.map((annotation, index) => (
                      <button
                        key={`${annotation.title}-${index}`}
                        type="button"
                        className="waypoint-row"
                        onClick={() => setViewerNonce((value) => value + 1)}
                      >
                        <span>{index + 1}</span>
                        <strong>{annotation.title}</strong>
                      </button>
                    ))
                  ) : (
                    <div className="empty-state">No waypoints exported.</div>
                  )}
                </div>
              </aside>
            </div>
          </>
        ) : (
          <div className="app-empty">{loading ? "Loading tours..." : "No tour selected."}</div>
        )}
      </section>
    </main>
  );
}

function StatusBadge({ status }: { status: string }) {
  return <span className={`status-badge status-${status}`}>{status}</span>;
}

function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="error-banner">
      <AlertTriangle size={18} aria-hidden="true" />
      <span>{message}</span>
    </div>
  );
}

function MetricStrip({ tour }: { tour: TourManifest }) {
  const metrics = [
    ["Frames", tour.metrics.frames],
    ["Registered", tour.metrics.registered_frames],
    ["Sparse pts", tour.metrics.sparse_points],
    ["Gaussians", tour.metrics.gaussians]
  ];
  return (
    <div className="metric-strip">
      {metrics.map(([label, value]) => (
        <div className="metric" key={label}>
          <Gauge size={15} aria-hidden="true" />
          <span>{label}</span>
          <strong>{value}</strong>
        </div>
      ))}
    </div>
  );
}
