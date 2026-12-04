import React from "react";
import { Play, RotateCcw, Shield, WifiOff } from "lucide-react";
import { useCommuteStore } from "../../store/useCommuteStore";

const DEMO_STEPS = [
  {
    label: "1. Problem (300 Map)",
    action: (s) => {
      s.setActiveTab("map");
      s.setDay("Mon");
    },
    caption: "Peak-hour ORR/Bellary/Hosur solo commuters across 4 tech parks (all pins offset ~250 m).",
  },
  {
    label: "2. Match E006",
    action: (s) => {
      s.setActiveTab("map");
      s.setDay("Mon");
      s.selectCommuter("E006");
    },
    caption: "E006 (Sneha, Bellandur → ETV) matches E001 (Aarav) with high overlap, low detour & 3 shared days.",
  },
  {
    label: "3. Hybrid Thu + E024",
    action: (s) => {
      s.setActiveTab("map");
      s.setDay("Thu");
      s.selectCommuter("E024");
    },
    caption: "On Thursday pools reshuffle; E024 (06:45) shows the transparent no-match explanation & suggestion.",
  },
  {
    label: "4. Impact & ESG",
    action: (s) => {
      s.setDay("Mon");
      s.setActiveTab("impact");
    },
    caption: "Live animated CO₂ savings, cars removed, company ESG leaderboard, What-If simulator & CSV export.",
  },
];

export default function DemoBar() {
  const store = useCommuteStore();
  const { routingStatus, resetDemo, dataset, setShowTrustModal, demoStep, setDemoStep } = store;

  return (
    <div className="space-y-2">
      {/* Routing API Degraded Banner (Test 9) */}
      {routingStatus?.degraded && (
        <div className="flex items-center justify-between gap-2 rounded-xl border border-amber-500/50 bg-amber-950/60 px-3 py-1.5 text-xs text-amber-200">
          <div className="flex items-center gap-2">
            <WifiOff className="h-4 w-4 text-amber-400" />
            <span>
              <strong>Routing Fallback Active:</strong> {routingStatus.message}
            </span>
          </div>
          <span className="rounded bg-amber-500/20 px-2 py-0.5 text-[10px] font-bold uppercase">
            Cached GeoJSON
          </span>
        </div>
      )}

      {/* Guided 3-Min Demo Bar + Trust + Reset */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-slate-800 bg-slate-900/80 px-3 py-2 text-xs">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="flex items-center gap-1 font-bold text-sky-400">
            <Play className="h-3.5 w-3.5" /> 3-Min Demo Script:
          </span>
          {DEMO_STEPS.map((st, idx) => (
            <button
              key={st.label}
              onClick={() => {
                setDemoStep(idx + 1);
                st.action(store);
              }}
              className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
                demoStep === idx + 1
                  ? "bg-sky-500 text-slate-950"
                  : "bg-slate-800 text-slate-300 hover:bg-slate-700"
              }`}
            >
              {st.label}
            </button>
          ))}
          {demoStep > 0 && (
            <span className="ml-1 text-[11px] text-slate-400">{DEMO_STEPS[demoStep - 1]?.caption}</span>
          )}
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowTrustModal(true)}
            className="flex items-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-950/50 px-2.5 py-1 text-[11px] font-semibold text-emerald-300 hover:bg-emerald-900/60"
          >
            <Shield className="h-3.5 w-3.5" /> Trust & Privacy
          </button>
          <button
            onClick={() => {
              setDemoStep(0);
              resetDemo(dataset);
            }}
            className="flex items-center gap-1 rounded-lg border border-rose-500/40 bg-rose-950/40 px-2.5 py-1 text-[11px] font-semibold text-rose-200 hover:bg-rose-900/60"
          >
            <RotateCcw className="h-3.5 w-3.5" /> Reset Demo
          </button>
        </div>
      </div>
    </div>
  );
}
