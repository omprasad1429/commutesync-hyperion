import React from "react";
import {
  AlertTriangle,
  BadgeCheck,
  Bike,
  Car,
  CheckCircle2,
  Clock,
  Send,
  Shield,
  Star,
  Train,
  X,
} from "lucide-react";
import { useCommuteStore } from "../../store/useCommuteStore";

const DAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri"];

export default function CommuterPanel() {
  const {
    day,
    selectedCommuterDetail,
    selectCommuter,
    requestPool,
    acceptPool,
    declinePool,
    setShowTrustModal,
  } = useCommuteStore();

  if (!selectedCommuterDetail) {
    return (
      <div className="flex h-full flex-col justify-center rounded-2xl border border-slate-800 bg-slate-900/90 p-5 shadow-lg">
        <div className="text-center">
          <Car className="mx-auto mb-2.5 h-8 w-8 text-sky-400/80" />
          <h3 className="text-sm font-bold text-white">Find a Carpool or Transit Match</h3>
          <p className="mt-1 text-xs text-slate-400">
            Click any pin on the map, or try one of these sample commuters:
          </p>
        </div>
        <div className="mt-3 space-y-1.5">
          <button
            onClick={() => selectCommuter("E006")}
            className="flex w-full items-center justify-between rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-2 text-left text-xs hover:border-emerald-500/60 hover:bg-slate-800/70"
          >
            <div>
              <div className="font-semibold text-white">Sneha Kulkarni (E006)</div>
              <div className="text-[11px] text-slate-400">Bellandur → Embassy Tech Village • 08:20</div>
            </div>
            <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
              High Match
            </span>
          </button>
          <button
            onClick={() => selectCommuter("E010")}
            className="flex w-full items-center justify-between rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-2 text-left text-xs hover:border-sky-500/60 hover:bg-slate-800/70"
          >
            <div>
              <div className="font-semibold text-white">Lakshmi Bhat (E010)</div>
              <div className="text-[11px] text-slate-400">Yelahanka → Manyata Tech Park • 08:35</div>
            </div>
            <span className="rounded-md bg-sky-500/15 px-2 py-0.5 text-[10px] font-semibold text-sky-300">
              North Corridor
            </span>
          </button>
          <button
            onClick={() => selectCommuter("E024")}
            className="flex w-full items-center justify-between rounded-xl border border-slate-800 bg-slate-950/80 px-3 py-2 text-left text-xs hover:border-amber-500/60 hover:bg-slate-800/70"
          >
            <div>
              <div className="font-semibold text-white">Ishita Banerjee (E024)</div>
              <div className="text-[11px] text-slate-400">Bellandur → Embassy Tech Village • 06:45</div>
            </div>
            <span className="rounded-md bg-amber-500/15 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
              Early / No Match
            </span>
          </button>
        </div>
      </div>
    );
  }

  const p = selectedCommuterDetail.rider_profile;
  const matches = selectedCommuterDetail.matches || [];
  const flm = selectedCommuterDetail.first_last_mile;
  const assignedPool = selectedCommuterDetail.assigned_pool;

  return (
    <div className="flex h-full flex-col rounded-2xl border border-slate-800 bg-slate-900/90 p-3.5 shadow-lg">
      {/* Header Profile */}
      <div className="flex items-start justify-between gap-2 border-b border-slate-800 pb-3">
        <div>
          <div className="flex items-center gap-1.5">
            <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-xs font-bold text-sky-300">
              {p.id}
            </span>
            <h3 className="text-sm font-bold text-white">{p.name}</h3>
            {p.verified && (
              <button
                onClick={() => setShowTrustModal(true)}
                title="Mock Corporate Verification Badge — Click for details"
                className="inline-flex items-center gap-0.5 rounded-full bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-300 hover:bg-emerald-500/25"
              >
                <BadgeCheck className="h-3 w-3" /> Verified
              </button>
            )}
          </div>
          <div className="mt-0.5 text-xs text-slate-400">
            {p.company} • <span className="text-slate-300">{p.work_email}</span>
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-slate-300">
            <span>
              Zone: <strong>{p.home_area}</strong> (~250m offset)
            </span>
            <span>→ {p.office_id}</span>
            <span className="flex items-center gap-0.5 text-amber-300">
              <Star className="h-3 w-3 fill-amber-400" /> {p.rating}
            </span>
            {p.women_only_pref && (
              <span className="inline-flex items-center gap-0.5 rounded bg-pink-500/20 px-1.5 py-0.5 text-[10px] text-pink-300">
                <Shield className="h-2.5 w-2.5" /> Women-only
              </span>
            )}
          </div>
        </div>
        <button
          onClick={() => selectCommuter(null)}
          className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Roster & Departure Info */}
      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-950/70 px-3 py-2 text-xs">
        <div className="flex items-center gap-1">
          {DAY_LABELS.map((d, idx) => {
            const active = p.roster[idx] === "1";
            return (
              <span
                key={d}
                className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                  d === day
                    ? active
                      ? "bg-sky-500 text-slate-950"
                      : "bg-rose-500/30 text-rose-200 ring-1 ring-rose-400"
                    : active
                    ? "bg-emerald-500/20 text-emerald-300"
                    : "bg-slate-800 text-slate-500"
                }`}
              >
                {d}
              </span>
            );
          })}
        </div>
        <div className="flex items-center gap-2 text-[11px] text-slate-300">
          <Clock className="h-3.5 w-3.5 text-sky-400" />
          <span>
            {p.depart_time} (±{p.flex_min}m)
          </span>
          <span className="rounded bg-slate-800 px-1.5 py-0.5 capitalize text-slate-200">
            {p.vehicle_type} {p.seats_available > 0 ? `(${p.seats_available} seats)` : ""}
          </span>
        </div>
      </div>

      {/* Matches or No-Match Explanation */}
      <div className="custom-scrollbar mt-3 flex-1 space-y-3 overflow-y-auto pr-1">
        <div>
          <h4 className="mb-1.5 text-xs font-bold uppercase tracking-wider text-slate-400">
            Top Carpool Matches on {day}
          </h4>

          {matches.length === 0 ? (
            <div className="rounded-xl border border-amber-500/40 bg-amber-950/30 p-3 text-xs">
              <div className="flex items-start gap-2 font-semibold text-amber-300">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{selectedCommuterDetail.no_match_reason}</span>
              </div>
              {selectedCommuterDetail.suggestion && (
                <p className="mt-1.5 text-[11px] text-amber-100/90">
                  💡 <strong>Suggestion:</strong> {selectedCommuterDetail.suggestion}
                </p>
              )}
            </div>
          ) : (
            <div className="space-y-2">
              {matches.map((m) => (
                <div
                  key={m.driver}
                  className="rounded-xl border border-slate-800 bg-slate-950/80 p-2.5 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-1.5 font-bold text-white">
                      <span>{m.driver_name}</span>
                      <span className="font-mono text-[10px] text-slate-400">({m.driver})</span>
                      {m.verified && <BadgeCheck className="h-3.5 w-3.5 text-emerald-400" />}
                    </div>
                    <span className="rounded-full bg-emerald-500/20 px-2 py-0.5 text-[11px] font-bold text-emerald-300">
                      Score {m.score}
                    </span>
                  </div>
                  <div className="mt-1 text-[11px] text-slate-400">
                    {m.driver_company} • {m.vehicle_type} • Pickup: {m.pickup_zone} •{" "}
                    <strong>{m.seats_left} seat(s)</strong>
                  </div>
                  <div className="mt-1.5 rounded-lg bg-slate-900 px-2.5 py-1.5 text-[11px] text-sky-200">
                    {m.why}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Assigned Pool Quick Action */}
        {assignedPool && (
          <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-2.5 text-xs">
            <div className="flex items-center justify-between font-semibold text-emerald-300">
              <span>Assigned Pool: {assignedPool.id}</span>
              <span className="uppercase">{assignedPool.status}</span>
            </div>
            <div className="mt-1 text-[11px] text-slate-300">
              Members: {assignedPool.member_ids.join(", ")} • {assignedPool.total_km} km
            </div>
            <div className="mt-2 flex gap-1.5">
              <button
                onClick={() => requestPool(assignedPool.id)}
                className="flex flex-1 items-center justify-center gap-1 rounded-lg bg-sky-600/80 py-1 text-[11px] font-semibold text-white hover:bg-sky-500"
              >
                <Send className="h-3 w-3" /> Request
              </button>
              <button
                onClick={() => acceptPool(assignedPool.id)}
                className="flex flex-1 items-center justify-center gap-1 rounded-lg bg-emerald-600 py-1 text-[11px] font-semibold text-white hover:bg-emerald-500"
              >
                <CheckCircle2 className="h-3 w-3" /> Accept Pool
              </button>
              <button
                onClick={() => declinePool(assignedPool.id)}
                className="rounded-lg bg-slate-800 px-2.5 py-1 text-[11px] text-rose-300 hover:bg-slate-700"
              >
                Decline
              </button>
            </div>
          </div>
        )}

        {/* Step 7: First / Last Mile Micro-Mobility Comparison */}
        {flm && (
          <div className="rounded-xl border border-violet-500/30 bg-violet-950/20 p-3 text-xs">
            <div className="flex items-center gap-1.5 font-bold text-violet-200">
              <Train className="h-4 w-4 text-violet-400" />
              First / Last Mile Micro-Mobility Option
            </div>
            {flm.available ? (
              <div className="mt-1.5 space-y-1 text-[11px] text-slate-300">
                <div>
                  <Bike className="mr-1 inline h-3.5 w-3.5 text-emerald-400" />
                  E-scooter ({flm.scooter_km} km) + <strong>{flm.line}</strong> ({flm.board_stop.name} →{" "}
                  {flm.alight_stop.name}, {flm.transit_km} km)
                </div>
                <div className="flex flex-wrap gap-2 pt-1">
                  <span className="rounded bg-slate-900 px-2 py-0.5">
                    Transit: <strong>{flm.door_to_door_min} min</strong> ({flm.co2_kg} kg CO₂)
                  </span>
                  <span className="rounded bg-slate-900 px-2 py-0.5">
                    Solo Car: <strong>{flm.driving.duration_min} min</strong> ({flm.driving.co2_kg} kg CO₂)
                  </span>
                  <span className="rounded bg-emerald-500/20 px-2 py-0.5 font-bold text-emerald-300">
                    Saves {flm.co2_saved_kg} kg CO₂
                  </span>
                </div>
              </div>
            ) : (
              <p className="mt-1 text-[11px] text-slate-400">{flm.reason}</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
