import React, { useEffect, useState } from "react";
import { BarChart3, Layers, Leaf, Map as MapIcon, RotateCcw, Shield } from "lucide-react";
import { useCommuteStore } from "./store/useCommuteStore";
import ControlBar from "./components/controls/ControlBar";
import CommuteMap from "./components/map/CommuteMap";
import PoolList from "./components/pools/PoolList";
import CommuterPanel from "./components/commuter/CommuterPanel";
import ImpactDashboard from "./components/impact/ImpactDashboard";
import DemoBar from "./components/demo/DemoBar";
import TrustModal from "./components/trust/TrustModal";

export default function App() {
  const {
    initAll,
    activeTab,
    setActiveTab,
    impact,
    pools,
    loading,
    toast,
    dataset,
    resetDemo,
    setShowTrustModal,
  } = useCommuteStore();
  const [flyTarget, setFlyTarget] = useState(null);

  useEffect(() => {
    initAll();
  }, [initAll]);

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      {/* Clean Single Top Navbar */}
      <header className="sticky top-0 z-[1500] border-b border-slate-800 bg-slate-950/95 px-4 py-2.5 backdrop-blur">
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-500 to-sky-500 text-slate-950 shadow-lg">
              <Leaf className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-extrabold tracking-tight text-white">CommuteSync</h1>
              <p className="text-[11px] text-slate-400">Bengaluru Tech Park Commute Optimizer</p>
            </div>
          </div>

          {/* Primary Navigation Tabs */}
          <div className="flex rounded-xl border border-slate-800 bg-slate-900 p-1 text-xs">
            <button
              onClick={() => setActiveTab("map")}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-semibold transition ${
                activeTab === "map" ? "bg-sky-500 text-slate-950" : "text-slate-300 hover:text-white"
              }`}
            >
              <MapIcon className="h-3.5 w-3.5" /> Map & Match
            </button>
            <button
              onClick={() => setActiveTab("pools")}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-semibold transition ${
                activeTab === "pools" ? "bg-sky-500 text-slate-950" : "text-slate-300 hover:text-white"
              }`}
            >
              <Layers className="h-3.5 w-3.5" /> Pools & Shuttles ({pools.length})
            </button>
            <button
              onClick={() => setActiveTab("impact")}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-semibold transition ${
                activeTab === "impact" ? "bg-emerald-500 text-slate-950" : "text-slate-300 hover:text-white"
              }`}
            >
              <BarChart3 className="h-3.5 w-3.5" /> CO₂ Impact ({impact ? `${impact.saved_kg} kg` : "..."})
            </button>
          </div>

          {/* Utility Actions */}
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowTrustModal(true)}
              className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
            >
              <Shield className="h-3.5 w-3.5 text-emerald-400" /> Privacy
            </button>
            <button
              onClick={() => resetDemo(dataset)}
              className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
            >
              <RotateCcw className="h-3.5 w-3.5 text-sky-400" /> Reset
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto flex w-full max-w-[1600px] flex-1 flex-col gap-3 p-3 sm:p-4">
        <DemoBar />
        <ControlBar onFlyTo={setFlyTarget} />

        {loading && (
          <div className="rounded-xl border border-sky-500/30 bg-sky-950/40 px-3 py-1.5 text-xs text-sky-200">
            Updating routes and carpool matches...
          </div>
        )}

        {activeTab === "map" && (
          <div className="grid flex-1 grid-cols-1 gap-3 lg:grid-cols-12">
            <div className="h-[540px] lg:col-span-7 lg:h-[calc(100vh-185px)] lg:min-h-[560px]">
              <CommuteMap flyTarget={flyTarget} />
            </div>
            <div className="grid grid-cols-1 gap-3 lg:col-span-5 lg:h-[calc(100vh-185px)] lg:min-h-[560px] lg:grid-rows-2">
              <div className="min-h-[260px] overflow-hidden">
                <CommuterPanel />
              </div>
              <div className="min-h-[260px] overflow-hidden">
                <PoolList />
              </div>
            </div>
          </div>
        )}

        {activeTab === "pools" && (
          <div className="grid flex-1 grid-cols-1 gap-3 lg:grid-cols-12">
            <div className="h-[600px] lg:col-span-7">
              <PoolList />
            </div>
            <div className="h-[600px] lg:col-span-5">
              <CommuterPanel />
            </div>
          </div>
        )}

        {activeTab === "impact" && <ImpactDashboard />}
      </main>

      <TrustModal />

      {/* Toast Notification */}
      {toast && (
        <div
          className={`fixed bottom-4 right-4 z-[2500] rounded-xl border px-4 py-2.5 text-xs font-semibold shadow-2xl ${
            toast.type === "error"
              ? "border-rose-500 bg-rose-950 text-rose-100"
              : toast.type === "success"
              ? "border-emerald-500 bg-emerald-950 text-emerald-100"
              : "border-sky-500 bg-slate-900 text-sky-100"
          }`}
        >
          {toast.msg}
        </div>
      )}
    </div>
  );
}
