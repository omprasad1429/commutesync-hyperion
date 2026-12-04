import { create } from "zustand";

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

async function apiJson(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json();
}

export const useCommuteStore = create((set, get) => ({
  day: "Mon",
  dataset: "300",
  filters: {
    company: "",
    park: "",
    womenOnly: false,
    vehicle: "",
    mode: "",
    showStops: false,
    clusterPins: true,
    showTraffic: true,
  },
  offices: [],
  commuters: [],
  pools: [],
  stops: [],
  impact: null,
  whatIf: null,
  whatIfPct: 30,
  selectedCommuterId: null,
  selectedCommuterDetail: null,
  selectedCommuterRoute: null,
  selectedPoolId: null,
  routingStatus: { degraded: false, provider: "cache", message: "Using cached road routes" },
  forceOfflineRouting: false,
  routeEstimatorMode: false,
  estimatorPoints: [],
  estimatorResult: null,
  userLocation: null,
  activeTab: "map",
  showTrustModal: false,
  demoStep: 0,
  loading: false,
  toast: null,

  setToast: (msg, type = "info") => {
    set({ toast: msg ? { msg, type, id: Date.now() } : null });
    if (msg) {
      setTimeout(() => {
        const cur = get().toast;
        if (cur && cur.msg === msg) set({ toast: null });
      }, 4200);
    }
  },

  setActiveTab: (activeTab) => set({ activeTab }),
  setShowTrustModal: (showTrustModal) => set({ showTrustModal }),
  setDemoStep: (demoStep) => set({ demoStep }),
  setSelectedPoolId: (selectedPoolId) => set({ selectedPoolId }),
  setForceOfflineRouting: (forceOfflineRouting) => set({ forceOfflineRouting }),

  toggleRouteEstimator: () =>
    set((s) => ({
      routeEstimatorMode: !s.routeEstimatorMode,
      estimatorPoints: [],
      estimatorResult: null,
    })),

  initAll: async () => {
    set({ loading: true });
    try {
      const [offRes, stopsRes] = await Promise.all([apiJson("/offices"), apiJson("/stops")]);
      set({ offices: offRes.offices || [], stops: stopsRes.stops || [] });
      await get().refreshDayData();
      await get().fetchWhatIf(get().whatIfPct);
    } catch (err) {
      get().setToast(`Failed to connect to backend API: ${err.message}`, "error");
    } finally {
      set({ loading: false });
    }
  },

  refreshDayData: async () => {
    const { day, filters, selectedCommuterId } = get();
    const qs = new URLSearchParams({
      day,
      company: filters.company,
      park: filters.park,
      women_only: String(filters.womenOnly),
      vehicle: filters.vehicle,
    }).toString();

    const poolQs = new URLSearchParams({
      day,
      mode: filters.mode,
      park: filters.park,
    }).toString();

    try {
      const [commRes, poolRes, impRes] = await Promise.all([
        apiJson(`/commuters?${qs}`),
        apiJson(`/pools?${poolQs}`),
        apiJson(`/impact?scope=park&day=${day}`),
      ]);

      set({
        commuters: commRes.commuters || [],
        dataset: commRes.dataset || get().dataset,
        pools: poolRes.pools || [],
        impact: impRes,
        routingStatus: commRes.routing_status || get().routingStatus,
      });

      if (selectedCommuterId) {
        await get().selectCommuter(selectedCommuterId);
      }
    } catch (err) {
      get().setToast(`Failed to refresh ${day} data: ${err.message}`, "error");
    }
  },

  setDay: async (day) => {
    set({ day, loading: true });
    try {
      await get().refreshDayData();
      await get().fetchWhatIf(get().whatIfPct);
    } finally {
      set({ loading: false });
    }
  },

  setFilter: async (key, value) => {
    set((s) => ({ filters: { ...s.filters, [key]: value } }));
    if (["company", "park", "womenOnly", "vehicle", "mode"].includes(key)) {
      await get().refreshDayData();
    }
  },

  selectCommuter: async (commuterId) => {
    if (!commuterId) {
      set({ selectedCommuterId: null, selectedCommuterDetail: null, selectedCommuterRoute: null });
      return;
    }
    const { day } = get();
    set({ selectedCommuterId: commuterId });
    try {
      const [detail, routeRes] = await Promise.all([
        apiJson(`/match/${commuterId}?day=${day}`),
        apiJson(`/routes/${commuterId}`),
      ]);
      set({
        selectedCommuterDetail: detail,
        selectedCommuterRoute: routeRes,
        selectedPoolId: detail.assigned_pool ? detail.assigned_pool.id : get().selectedPoolId,
        routingStatus: detail.routing_status || get().routingStatus,
      });
    } catch (err) {
      get().setToast(`Could not load matches for ${commuterId}: ${err.message}`, "error");
    }
  },

  requestPool: async (poolId) => {
    const { day } = get();
    const res = await apiJson(`/pools/${poolId}/request`, {
      method: "POST",
      body: JSON.stringify({ day }),
    });
    get().setToast(res.message, "info");
    await get().refreshDayData();
  },

  acceptPool: async (poolId) => {
    const { day } = get();
    const res = await apiJson(`/pools/${poolId}/accept`, {
      method: "POST",
      body: JSON.stringify({ day }),
    });
    get().setToast(res.message, "success");
    await get().refreshDayData();
  },

  declinePool: async (poolId) => {
    const { day } = get();
    const res = await apiJson(`/pools/${poolId}/decline`, {
      method: "POST",
      body: JSON.stringify({ day }),
    });
    get().setToast(res.message, "warning");
    await get().refreshDayData();
  },

  addEstimatorPoint: async (latlng) => {
    const pts = [...get().estimatorPoints, latlng];
    if (pts.length === 1) {
      set({ estimatorPoints: pts, estimatorResult: null });
      get().setToast("Start point pinned. Click destination on map to calculate route.", "info");
      return;
    }
    const p1 = pts[0];
    const p2 = pts[1];
    set({ estimatorPoints: [p1, p2] });
    try {
      const res = await apiJson("/routes/estimate", {
        method: "POST",
        body: JSON.stringify({
          start_lat: p1.lat,
          start_lon: p1.lng,
          end_lat: p2.lat,
          end_lon: p2.lng,
          force_offline: get().forceOfflineRouting,
        }),
      });
      set({
        estimatorResult: res,
        routingStatus: res.routing_status || get().routingStatus,
      });
    } catch (err) {
      get().setToast(`Route estimation failed: ${err.message}`, "error");
    }
  },

  clearEstimator: () => set({ estimatorPoints: [], estimatorResult: null }),

  fetchWhatIf: async (joinPct) => {
    const { day } = get();
    set({ whatIfPct: joinPct });
    const res = await apiJson(`/impact/what-if?join_pct=${joinPct}&day=${day}`);
    set({ whatIf: res });
  },

  searchPlaces: async (query) => {
    const res = await apiJson(`/geocode?q=${encodeURIComponent(query)}`);
    return res.results || [];
  },

  resetDemo: async (dataset = "300") => {
    set({ loading: true });
    try {
      const res = await apiJson(`/demo/reset?dataset=${dataset}`, { method: "POST" });
      set({
        day: "Mon",
        dataset,
        selectedCommuterId: null,
        selectedCommuterDetail: null,
        selectedCommuterRoute: null,
        selectedPoolId: null,
        estimatorPoints: [],
        estimatorResult: null,
        filters: {
          company: "",
          park: "",
          womenOnly: false,
          vehicle: "",
          mode: "",
          showStops: false,
          clusterPins: true,
          showTraffic: true,
        },
      });
      await get().refreshDayData();
      await get().fetchWhatIf(30);
      get().setToast(res.message, "success");
    } finally {
      set({ loading: false });
    }
  },

  locateUser: () => {
    if (!navigator.geolocation) {
      // Simulated Bellandur ORR GPS preview fallback
      set({
        userLocation: { lat: 12.9278, lon: 77.6762, accuracy: 85, simulated: true },
      });
      get().setToast("GPS API unavailable; showing Bellandur ORR live preview.", "info");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        set({
          userLocation: {
            lat: pos.coords.latitude,
            lon: pos.coords.longitude,
            accuracy: Math.round(pos.coords.accuracy),
            simulated: false,
          },
        });
        get().setToast("Live GPS location locked.", "success");
      },
      () => {
        set({
          userLocation: { lat: 12.9278, lon: 77.6762, accuracy: 85, simulated: true },
        });
        get().setToast("Browser GPS denied; using Bellandur ORR Bengaluru preview.", "info");
      },
      { enableHighAccuracy: true, timeout: 5000 }
    );
  },

  exportEsgCsvUrl: () => `${API_BASE}/impact/export?day=${get().day}`,
}));
