import React from "react";
import { BadgeCheck, Lock, MapPin, ShieldCheck, X } from "lucide-react";
import { useCommuteStore } from "../../store/useCommuteStore";

export default function TrustModal() {
  const { showTrustModal, setShowTrustModal } = useCommuteStore();
  if (!showTrustModal) return null;

  return (
    <div className="fixed inset-0 z-[2000] flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
      <div className="w-full max-w-lg rounded-2xl border border-slate-700 bg-slate-900 p-5 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-emerald-400" />
            <h2 className="text-base font-bold text-white">Trust, Privacy & Mock Verification</h2>
          </div>
          <button
            onClick={() => setShowTrustModal(false)}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-3 text-xs text-slate-300">
          <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-3">
            <div className="flex items-center gap-1.5 font-bold text-emerald-300">
              <BadgeCheck className="h-4 w-4" /> Corporate Domain Verification (Mock)
            </div>
            <p className="mt-1 text-slate-300">
              Commuters verify via tech-park corporate email domains (e.g., <code>@nimbuslabs.example</code>). Verified
              badges contribute to the <strong>10% Trust Bonus</strong> in matching scores.
            </p>
          </div>

          <div className="rounded-xl border border-sky-500/30 bg-sky-950/20 p-3">
            <div className="flex items-center gap-1.5 font-bold text-sky-300">
              <MapPin className="h-4 w-4" /> 250 m Home Privacy Offset
            </div>
            <p className="mt-1 text-slate-300">
              All map pins are offset by ~200–300 m (<code>privacy.home_offset_m: 250</code> in{" "}
              <code>config.yaml</code>). Pools expose only approximate pickup zones (e.g.,{" "}
              <em>“Bellandur junction (approx.)”</em>) — exact home addresses are never stored or shared.
            </p>
          </div>

          <div className="rounded-xl border border-pink-500/30 bg-pink-950/20 p-3">
            <div className="flex items-center gap-1.5 font-bold text-pink-300">
              <Lock className="h-4 w-4" /> Women-Only Pool Preference & Synthetic Data Notice
            </div>
            <p className="mt-1 text-slate-300">
              Commuters with <code>women_only_pref</code> are strictly matched only with verified women drivers/riders.
              All names, emails, ratings, and $\text{CO}_2$ savings are fictional estimates for the Hyperion 2026
              prototype.
            </p>
          </div>
        </div>

        <div className="mt-4 flex justify-end">
          <button
            onClick={() => setShowTrustModal(false)}
            className="rounded-xl bg-sky-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400"
          >
            Got it
          </button>
        </div>
      </div>
    </div>
  );
}
