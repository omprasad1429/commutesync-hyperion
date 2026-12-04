import React, { useEffect, useMemo, useRef } from "react";
import {
  Circle,
  CircleMarker,
  GeoJSON,
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  Tooltip,
  useMap,
  useMapEvents,
} from "react-leaflet";
import L from "leaflet";
import "leaflet.markercluster";
import { Crosshair, Layers, Route } from "lucide-react";
import { useCommuteStore } from "../../store/useCommuteStore";

const BENGALURU_CENTER = [12.955, 77.665];

const POOL_COLORS = [
  "#10b981",
  "#38bdf8",
  "#f59e0b",
  "#a855f7",
  "#ec4899",
  "#14b8a6",
  "#f97316",
  "#6366f1",
  "#84cc16",
  "#06b6d4",
];

// Traffic corridor polylines matching Section 4.2 corridors
const TRAFFIC_CORRIDORS = [
  {
    id: "ORR-South",
    label: "ORR Peak Traffic (Silk Board ↔ Marathahalli)",
    severity: "Severe • 14 km/h",
    color: "#ef4444",
    coords: [
      [12.9177, 77.623],
      [12.9212, 77.6644],
      [12.9278, 77.6762],
      [12.9358, 77.695],
      [12.9569, 77.7011],
    ],
  },
  {
    id: "Bellary-North",
    label: "Bellary Rd / Hebbal Corridor (Yelahanka ↔ Manyata)",
    severity: "High • 18 km/h",
    color: "#f97316",
    coords: [
      [13.1007, 77.5963],
      [13.063, 77.592],
      [13.0358, 77.597],
      [13.0475, 77.6205],
    ],
  },
  {
    id: "Hosur-ECP1",
    label: "Hosur Rd / Electronic City Corridor",
    severity: "High • 19 km/h",
    color: "#f59e0b",
    coords: [
      [12.9177, 77.623],
      [12.9041, 77.6248],
      [12.8832, 77.6422],
      [12.8456, 77.6603],
    ],
  },
];

function makeOfficeIcon(code) {
  return L.divIcon({
    className: "office-div-icon",
    html: `<div style="background:#0f172a;color:#38bdf8;border:2px solid #38bdf8;border-radius:10px;padding:3px 7px;font-weight:800;font-size:11px;box-shadow:0 4px 12px rgba(0,0,0,0.45);white-space:nowrap;">🏢 ${code}</div>`,
    iconSize: [56, 26],
    iconAnchor: [28, 13],
  });
}

function makeStopIcon(type) {
  const bg = type === "metro" ? "#6d28d9" : "#0369a1";
  const emoji = type === "metro" ? "🚇" : "🚌";
  return L.divIcon({
    className: "stop-div-icon",
    html: `<div style="background:${bg};color:#fff;border:1.5px solid #e2e8f0;border-radius:9999px;width:22px;height:22px;display:flex;align-items:center;justify-content:center;font-size:11px;box-shadow:0 2px 6px rgba(0,0,0,0.4);">${emoji}</div>`,
    iconSize: [22, 22],
    iconAnchor: [11, 11],
  });
}

function makeCommuterHtml(c, isSelected) {
  const color = !c.in_office_today
    ? "#64748b"
    : c.vehicle_type === "car"
    ? "#10b981"
    : c.vehicle_type === "bike"
    ? "#f59e0b"
    : "#38bdf8";
  const ring = isSelected ? "3px solid #facc15" : "2px solid #0f172a";
  const size = isSelected ? 16 : 11;
  return `<div style="width:${size}px;height:${size}px;border-radius:9999px;background:${color};border:${ring};opacity:${
    c.in_office_today ? 0.95 : 0.45
  };box-shadow:0 1px 4px rgba(0,0,0,0.5);"></div>`;
}

function CommuterClusterLayer({ commuters, selectedId, clusterEnabled, onSelect }) {
  const map = useMap();
  const groupRef = useRef(null);

  useEffect(() => {
    if (groupRef.current) {
      map.removeLayer(groupRef.current);
      groupRef.current = null;
    }

    const layer = clusterEnabled
      ? L.markerClusterGroup({
          chunkedLoading: true,
          maxClusterRadius: 36,
          disableClusteringAtZoom: 14,
          spiderfyOnMaxZoom: true,
        })
      : L.layerGroup();

    commuters.forEach((c) => {
      const isSelected = c.id === selectedId;
      const icon = L.divIcon({
        className: "commuter-dot-icon",
        html: makeCommuterHtml(c, isSelected),
        iconSize: isSelected ? [16, 16] : [11, 11],
        iconAnchor: isSelected ? [8, 8] : [5, 5],
      });
      const marker = L.marker([c.home_lat, c.home_lon], { icon });
      marker.bindTooltip(
        `<div style="font-size:11px;"><strong>${c.id} • ${c.name}</strong><br/>${c.company} → ${c.office_id}<br/>${c.home_area} (offset ~250m) • ${c.depart_time}<br/>${
          c.in_office_today ? "In office today" : "WFH / Off today"
        }</div>`,
        { direction: "top", offset: [0, -6] }
      );
      marker.on("click", () => onSelect(c.id));
      layer.addLayer(marker);
    });

    map.addLayer(layer);
    groupRef.current = layer;

    return () => {
      if (groupRef.current) {
        map.removeLayer(groupRef.current);
      }
    };
  }, [map, commuters, selectedId, clusterEnabled, onSelect]);

  return null;
}

function MapInteractionHandler({ flyTarget }) {
  const map = useMap();
  const { routeEstimatorMode, addEstimatorPoint } = useCommuteStore();

  useMapEvents({
    click(e) {
      if (routeEstimatorMode) {
        addEstimatorPoint(e.latlng);
      }
    },
  });

  useEffect(() => {
    if (flyTarget) {
      map.flyTo([flyTarget.lat, flyTarget.lon], flyTarget.zoom || 13, { duration: 0.8 });
    }
  }, [flyTarget, map]);

  return null;
}

export default function CommuteMap({ flyTarget }) {
  const {
    offices,
    commuters,
    pools,
    stops,
    filters,
    selectedCommuterId,
    selectedCommuterDetail,
    selectedCommuterRoute,
    selectedPoolId,
    setSelectedPoolId,
    selectCommuter,
    routeEstimatorMode,
    toggleRouteEstimator,
    estimatorPoints,
    estimatorResult,
    clearEstimator,
    userLocation,
    locateUser,
    forceOfflineRouting,
    setForceOfflineRouting,
  } = useCommuteStore();

  const [showLayers, setShowLayers] = React.useState(false);

  const selectedCommuter = useMemo(
    () => commuters.find((c) => c.id === selectedCommuterId) || null,
    [commuters, selectedCommuterId]
  );

  const selectedPool = useMemo(
    () => pools.find((p) => p.id === selectedPoolId) || null,
    [pools, selectedPoolId]
  );

  const visiblePools = useMemo(() => {
    // Limit clutter on map when 300 commuters are loaded: show highlighted pool + top 18 pools + all shuttles
    const shuttles = pools.filter((p) => p.mode === "shuttle");
    const cars = pools.filter((p) => p.mode !== "shuttle").slice(0, 18);
    const merged = [...shuttles, ...cars];
    if (selectedPool && !merged.some((p) => p.id === selectedPool.id)) {
      merged.unshift(selectedPool);
    }
    return merged;
  }, [pools, selectedPool]);

  return (
    <div className="relative h-full w-full overflow-hidden rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl">
      <MapContainer
        center={BENGALURU_CENTER}
        zoom={11}
        scrollWheelZoom
        className="h-full w-full"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <MapInteractionHandler flyTarget={flyTarget} />

        {/* Peak Traffic Corridor Overlay */}
        {filters.showTraffic &&
          TRAFFIC_CORRIDORS.map((tc) => (
            <Polyline
              key={tc.id}
              positions={tc.coords}
              pathOptions={{ color: tc.color, weight: 7, opacity: 0.25 }}
            >
              <Tooltip sticky>
                <div className="text-xs font-medium">
                  <div>{tc.label}</div>
                  <div className="text-amber-600">{tc.severity}</div>
                </div>
              </Tooltip>
            </Polyline>
          ))}

        {/* Pool-coloured Route Polylines */}
        {visiblePools.map((pool, idx) => {
          if (!pool.route_geojson) return null;
          const isSelected = pool.id === selectedPoolId;
          const isAccepted = pool.status === "accepted";
          const color =
            pool.mode === "shuttle"
              ? "#a855f7"
              : isAccepted
              ? "#22c55e"
              : POOL_COLORS[idx % POOL_COLORS.length];
          return (
            <GeoJSON
              key={`${pool.id}-${pool.status}-${isSelected}`}
              data={pool.route_geojson}
              style={{
                color,
                weight: isSelected ? 6 : isAccepted ? 5 : 3,
                opacity: isSelected || isAccepted ? 0.95 : 0.45,
                dashArray: pool.mode === "shuttle" ? "8 6" : undefined,
              }}
              eventHandlers={{
                click: () => setSelectedPoolId(pool.id),
              }}
            >
              <Tooltip sticky>
                <div className="text-xs">
                  <strong>
                    {pool.id} ({pool.mode.toUpperCase()})
                  </strong>
                  <div>
                    Members: {pool.member_ids.length} • {pool.total_km} km • +{pool.detour_min}m detour
                  </div>
                  <div>Status: {pool.status}</div>
                </div>
              </Tooltip>
            </GeoJSON>
          );
        })}

        {/* Selected Commuter Solo Route */}
        {selectedCommuterRoute?.geojson && (
          <GeoJSON
            key={`comm-route-${selectedCommuterId}-${selectedCommuterRoute.distance_km}`}
            data={selectedCommuterRoute.geojson}
            style={{
              color: "#facc15",
              weight: 4,
              opacity: 0.9,
              dashArray: "4 4",
            }}
          />
        )}

        {/* Privacy ~250m Pickup Zone Circle for Selected Commuter */}
        {selectedCommuter && (
          <Circle
            center={[selectedCommuter.home_lat, selectedCommuter.home_lon]}
            radius={250}
            pathOptions={{
              color: "#facc15",
              fillColor: "#facc15",
              fillOpacity: 0.14,
              weight: 1.5,
              dashArray: "4 4",
            }}
          >
            <Tooltip>
              Privacy pickup zone (~250 m offset around {selectedCommuter.home_area}; exact home hidden)
            </Tooltip>
          </Circle>
        )}

        {/* Shuttle Snapped Pickup Hub Pins */}
        {pools
          .filter((p) => p.mode === "shuttle" && p.pickup_points?.length)
          .map((p) =>
            p.pickup_points.map((pt, idx) => (
              <CircleMarker
                key={`${p.id}-hub-${idx}`}
                center={[pt.lat, pt.lon]}
                radius={7}
                pathOptions={{ color: "#f5f3ff", fillColor: "#8b5cf6", fillOpacity: 0.95, weight: 2 }}
              >
                <Tooltip>
                  Shuttle Hub: {pt.label} ({p.member_ids.length} riders)
                </Tooltip>
              </CircleMarker>
            ))
          )}

        {/* First/Last Mile Metro & Bus Stops */}
        {filters.showStops &&
          stops.map((s) => (
            <Marker key={s.id} position={[s.lat, s.lon]} icon={makeStopIcon(s.type)}>
              <Popup>
                <div className="text-xs text-slate-900">
                  <div className="font-bold">{s.name}</div>
                  <div>
                    Mode: {s.type.toUpperCase()} • Line: {s.line}
                  </div>
                </div>
              </Popup>
            </Marker>
          ))}

        {/* Tech Park Office Markers */}
        {offices.map((o) => (
          <Marker key={o.id} position={[o.lat, o.lon]} icon={makeOfficeIcon(o.id)}>
            <Popup>
              <div className="text-xs text-slate-900">
                <div className="font-bold">{o.name}</div>
                <div className="text-slate-600">{o.corridor}</div>
                <div className="mt-1 font-medium text-rose-600">
                  Peak Traffic: {o.peak_traffic?.congestion} ({o.peak_traffic?.avg_speed_kmh} km/h, +
                  {o.peak_traffic?.delay_min} min)
                </div>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Offset Home Pins (Clustered or Flat) */}
        <CommuterClusterLayer
          commuters={commuters}
          selectedId={selectedCommuterId}
          clusterEnabled={filters.clusterPins}
          onSelect={selectCommuter}
        />

        {/* Live GPS User Location */}
        {userLocation && (
          <>
            <Circle
              center={[userLocation.lat, userLocation.lon]}
              radius={userLocation.accuracy || 100}
              pathOptions={{ color: "#38bdf8", fillColor: "#38bdf8", fillOpacity: 0.15 }}
            />
            <CircleMarker
              center={[userLocation.lat, userLocation.lon]}
              radius={8}
              pathOptions={{ color: "#ffffff", fillColor: "#0284c7", fillOpacity: 1, weight: 2.5 }}
            >
              <Tooltip permanent direction="top">
                {userLocation.simulated ? "GPS Preview (Bellandur)" : "Your Live GPS"}
              </Tooltip>
            </CircleMarker>
          </>
        )}

        {/* Click-to-Estimate Custom Route */}
        {estimatorPoints.map((pt, idx) => (
          <CircleMarker
            key={`est-pt-${idx}`}
            center={[pt.lat, pt.lng]}
            radius={7}
            pathOptions={{ color: "#ffffff", fillColor: idx === 0 ? "#22c55e" : "#ef4444", fillOpacity: 1, weight: 2 }}
          >
            <Tooltip permanent>{idx === 0 ? "Start" : "End"}</Tooltip>
          </CircleMarker>
        ))}
        {estimatorResult?.geojson && (
          <GeoJSON
            key={`est-line-${estimatorResult.distance_km}-${estimatorResult.source}`}
            data={estimatorResult.geojson}
            style={{ color: "#f43f5e", weight: 5, opacity: 0.95 }}
          />
        )}
      </MapContainer>

      {/* Clean Floating Map Action Bar (Top-Right so Leaflet +/- zoom stays clear) */}
      <div className="pointer-events-none absolute right-3 top-3 z-[1000] flex items-center gap-2">
        <button
          onClick={locateUser}
          className="pointer-events-auto flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900/90 px-3 py-1.5 text-xs font-semibold text-sky-300 shadow-lg backdrop-blur hover:bg-slate-800"
          title="Show my current GPS location"
        >
          <Crosshair className="h-3.5 w-3.5" />
          My Location
        </button>
        <button
          onClick={toggleRouteEstimator}
          className={`pointer-events-auto flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold shadow-lg backdrop-blur transition ${
            routeEstimatorMode
              ? "border-rose-400 bg-rose-600/90 text-white"
              : "border-slate-700 bg-slate-900/90 text-slate-200 hover:bg-slate-800"
          }`}
          title="Click two points on the map to estimate route"
        >
          <Route className="h-3.5 w-3.5" />
          {routeEstimatorMode ? "Pick 2 Points..." : "Plan Route"}
        </button>
        <div className="pointer-events-auto relative">
          <button
            onClick={() => setShowLayers((v) => !v)}
            className="flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900/90 px-3 py-1.5 text-xs font-semibold text-slate-200 shadow-lg backdrop-blur hover:bg-slate-800"
          >
            <Layers className="h-3.5 w-3.5" />
            Layers
          </button>
          {showLayers && (
            <div className="absolute right-0 top-10 w-48 space-y-2 rounded-xl border border-slate-700 bg-slate-900/95 p-3 text-xs text-slate-200 shadow-2xl backdrop-blur">
              <label className="flex cursor-pointer items-center justify-between">
                <span>Traffic Corridors</span>
                <input
                  type="checkbox"
                  checked={filters.showTraffic}
                  onChange={() => useCommuteStore.getState().setFilter("showTraffic", !filters.showTraffic)}
                  className="accent-sky-500"
                />
              </label>
              <label className="flex cursor-pointer items-center justify-between">
                <span>Metro & Bus Stops</span>
                <input
                  type="checkbox"
                  checked={filters.showStops}
                  onChange={() => useCommuteStore.getState().setFilter("showStops", !filters.showStops)}
                  className="accent-sky-500"
                />
              </label>
              <label className="flex cursor-pointer items-center justify-between">
                <span>Cluster Map Pins</span>
                <input
                  type="checkbox"
                  checked={filters.clusterPins}
                  onChange={() => useCommuteStore.getState().setFilter("clusterPins", !filters.clusterPins)}
                  className="accent-sky-500"
                />
              </label>
            </div>
          )}
        </div>
      </div>

      {/* Route Estimator Result Pill */}
      {routeEstimatorMode && (
        <div className="absolute bottom-3 left-3 z-[1000] max-w-sm rounded-xl border border-slate-700 bg-slate-900/95 p-3 text-xs shadow-xl backdrop-blur">
          <div className="flex items-center justify-between gap-3">
            <span className="font-semibold text-rose-300">Interactive Route Estimator</span>
            <label className="flex cursor-pointer items-center gap-1 text-[11px] text-slate-400">
              <input
                type="checkbox"
                checked={forceOfflineRouting}
                onChange={(e) => setForceOfflineRouting(e.target.checked)}
                className="accent-amber-500"
              />
              Simulate API Down
            </label>
          </div>
          {estimatorResult ? (
            <div className="mt-1.5 space-y-1 text-slate-200">
              <div>
                Distance: <strong>{estimatorResult.distance_km} km</strong> • Duration:{" "}
                <strong>{estimatorResult.duration_min} min</strong>
              </div>
              <div className="text-[11px] text-slate-400">
                Source: <span className="font-mono text-sky-300">{estimatorResult.source}</span>
              </div>
              <button
                onClick={clearEstimator}
                className="mt-1 rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300 hover:bg-slate-700"
              >
                Clear Pins
              </button>
            </div>
          ) : (
            <p className="mt-1 text-slate-400">
              Click any 2 locations on the Bengaluru map to fetch & cache an OSRM route.
            </p>
          )}
        </div>
      )}

      {/* Map Legend */}
      <div className="pointer-events-none absolute bottom-3 right-3 z-[1000] hidden rounded-xl border border-slate-800 bg-slate-950/85 px-3 py-2 text-[11px] text-slate-300 shadow-lg backdrop-blur sm:block">
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1">
            <span className="inline-block h-2.5 w-2.5 rounded-full bg-emerald-500" /> Car Driver
          </span>
          <span className="flex items-center gap-1">
            <span className="inline-block h-2.5 w-2.5 rounded-full bg-amber-500" /> Bike (1 seat)
          </span>
          <span className="flex items-center gap-1">
            <span className="inline-block h-2.5 w-2.5 rounded-full bg-sky-400" /> Rider
          </span>
          <span className="flex items-center gap-1">
            <span className="inline-block h-0.5 w-4 border-b-2 border-dashed border-violet-400" /> Shuttle
          </span>
        </div>
      </div>

      {/* Selected Commuter Match Quick Badge */}
      {selectedCommuterDetail && !routeEstimatorMode && (
        <div className="pointer-events-none absolute bottom-3 left-3 z-[1000] rounded-lg border border-slate-700 bg-slate-950/90 px-3 py-1.5 text-xs text-slate-200 shadow-lg backdrop-blur">
          Selected: <strong className="text-amber-300">{selectedCommuterDetail.rider}</strong> (
          {selectedCommuterDetail.rider_profile.home_area} → {selectedCommuterDetail.rider_profile.office_id}) •{" "}
          {selectedCommuterDetail.matches.length} match(es)
        </div>
      )}
    </div>
  );
}
