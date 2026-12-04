import React, { useState } from "react";
import { Bus, Car, CheckCircle2, Clock, MapPin, Send, Sparkles, Users, XCircle } from "lucide-react";
import { useCommuteStore } from "../../store/useCommuteStore";

export default function PoolList() {
  const { pools, day, selectedPoolId, setSelectedPoolId, requestPool, acceptPool, declinePool, selectCommuter } =
    useCommuteStore();
  const [modeTab, setModeTab] = useState("all");

  const filtered = pools.filter((p) => (modeTab === "all" ? true : p.mode === modeTab));
  const carCount = pools.filter((p) => p.mode === "car" || p.mode === "bike").length;
  const shuttleCount = pools.filter((p) => p.mode === "shuttle").length;

  return (
    <div className="flex h-full flex-col rounded-2xl border border-slate-800 bg-slate-900/90 p-3 shadow-lg">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-bold text-white">Active Pools & Shuttles ({day})</h2>
          <p className="text-[11px] text-slate-400">
            {carCount} car/bike pools • {shuttleCount} DBSCAN shuttle cluster(s)
          </p>
        </div>
        <div className="flex rounded-lg border border-slate-800 bg-slate-950 p-0.5 text-[11px]">
          {[
            { k: "all", label: "All" },
            { k: "car", label: "Carpools" },
            { k: "bike", label: "Bikes" },
            { k: "shuttle", label: "Shuttles" },
          ].map((t) => (
            <button
              key={t.k}
              onClick={() => setModeTab(t.k)}
              className={`rounded-md px-2 py-1 font-medium ${
                modeTab === t.k ? "bg-sky-500 text-slate-950" : "text-slate-400 hover:text-white"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      <div className="custom-scrollbar flex-1 space-y-2.5 overflow-y-auto pr-1">
        {filtered.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-700 p-6 text-center text-xs text-slate-400">
            No {modeTab === "all" ? "" : modeTab} pools formed for {day}. Try switching days or resetting to 300 commuters.
          </div>
        ) : (
          filtered.map((pool) => {
            const isSelected = pool.id === selectedPoolId;
            const isAccepted = pool.status === "accepted";
            const isShuttle = pool.mode === "shuttle";
            return (
              <div
                key={pool.id}
                onClick={() => setSelectedPoolId(pool.id)}
                className={`cursor-pointer rounded-xl border p-3 transition ${
                  isSelected
                    ? "border-sky-400 bg-slate-800/90"
                    : isAccepted
                    ? "border-emerald-500/60 bg-emerald-950/20"
                    : "border-slate-800 bg-slate-950/70 hover:border-slate-700"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span
                      className={`flex h-7 w-7 items-center justify-center rounded-lg ${
                        isShuttle
                          ? "bg-violet-500/20 text-violet-300"
                          : pool.mode === "bike"
                          ? "bg-amber-500/20 text-amber-300"
                          : "bg-emerald-500/20 text-emerald-300"
                      }`}
                    >
                      {isShuttle ? <Bus className="h-4 w-4" /> : <Car className="h-4 w-4" />}
                    </span>
                    <div>
                      <div className="flex items-center gap-1.5 text-xs font-bold text-white">
                        <span>{pool.id}</span>
                        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-sky-300">
                          {pool.office_id}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-400">
                        {isShuttle ? "DBSCAN Cluster Shuttle" : `Driver: ${pool.driver_name}`}
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/15 px-2 py-0.5 text-[11px] font-bold text-sky-300">
                      <Sparkles className="h-3 w-3" /> {pool.score}
                    </span>
                    <div className="mt-0.5 text-[10px] capitalize text-slate-400">{pool.status}</div>
                  </div>
                </div>

                {/* Members & Pickup Order */}
                <div className="mt-2 flex flex-wrap gap-1">
                  {pool.member_ids.map((mid, i) => (
                    <button
                      key={mid}
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        selectCommuter(mid);
                      }}
                      className="rounded-md border border-slate-700 bg-slate-900 px-1.5 py-0.5 text-[10px] font-medium text-slate-200 hover:border-sky-400"
                    >
                      {mid} {pool.member_names?.[i]?.split(" ")[0] || ""}
                    </button>
                  ))}
                </div>

                <div className="mt-2 grid grid-cols-3 gap-1.5 rounded-lg bg-slate-900/90 p-2 text-[11px] text-slate-300">
                  <div className="flex items-center gap-1">
                    <MapPin className="h-3 w-3 text-emerald-400" />
                    {pool.total_km} km
                  </div>
                  <div className="flex items-center gap-1">
                    <Clock className="h-3 w-3 text-amber-400" />
                    +{pool.detour_min} min
                  </div>
                  <div className="flex items-center gap-1">
                    <Users className="h-3 w-3 text-sky-400" />
                    {isShuttle ? `${pool.member_ids.length}/${pool.shuttle_capacity || 12}` : `${pool.seats_left} left`}
                  </div>
                </div>

                <div className="mt-1.5 text-[11px] text-slate-400">
                  <div>
                    <strong className="text-slate-300">Pickup order:</strong> {pool.pickup_order.join(" → ")}
                  </div>
                  <div>
                    <strong className="text-slate-300">Core stability:</strong> {pool.stability}
                  </div>
                </div>

                {/* Request / Accept / Decline Actions */}
                <div className="mt-2.5 flex items-center gap-1.5">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      requestPool(pool.id);
                    }}
                    disabled={pool.status === "accepted"}
                    className="flex flex-1 items-center justify-center gap-1 rounded-lg border border-sky-500/40 bg-sky-950/60 py-1 text-[11px] font-semibold text-sky-300 hover:bg-sky-900/70 disabled:opacity-40"
                  >
                    <Send className="h-3 w-3" /> Request
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      acceptPool(pool.id);
                    }}
                    className="flex flex-1 items-center justify-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-600/90 py-1 text-[11px] font-semibold text-white hover:bg-emerald-500"
                  >
                    <CheckCircle2 className="h-3 w-3" /> {isAccepted ? "Accepted ✓" : "Accept"}
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      declinePool(pool.id);
                    }}
                    className="flex items-center justify-center gap-1 rounded-lg border border-rose-500/30 bg-rose-950/40 px-2.5 py-1 text-[11px] font-semibold text-rose-300 hover:bg-rose-900/60"
                  >
                    <XCircle className="h-3 w-3" />
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
