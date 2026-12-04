import React from "react";
import CountUp from "react-countup";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Award, Car, Download, Fuel, Leaf, Sliders, Trees } from "lucide-react";
import { useCommuteStore } from "../../store/useCommuteStore";

export default function ImpactDashboard() {
  const { impact, whatIf, whatIfPct, fetchWhatIf, exportEsgCsvUrl, day } = useCommuteStore();

  if (!impact) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-6 text-center text-xs text-slate-400">
        Loading sustainability impact metrics...
      </div>
    );
  }

  const parkChartData = (impact.items || []).map((item) => ({
    name: item.office_id || item.tech_park || "Park",
    Baseline: item.baseline_kg,
    Pooled: item.pooled_kg,
    Saved: item.saved_kg,
  }));

  return (
    <div className="space-y-4">
      {/* Honesty & Assumptions Banner */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-emerald-500/30 bg-emerald-950/25 px-4 py-2.5 text-xs">
        <div className="flex items-center gap-2 text-emerald-200">
          <Leaf className="h-4 w-4 text-emerald-400" />
          <span>
            <strong>{impact.disclaimer}</strong> • Petrol car assumption:{" "}
            <code className="rounded bg-slate-900 px-1 py-0.5 text-emerald-300">
              {impact.assumptions?.car_petrol_kg_per_km} kg/km
            </code>{" "}
            • Confirmed pools accepted: <strong>{impact.accepted_only?.pools_accepted || 0}</strong> (
            {impact.accepted_only?.saved_kg || 0} kg saved)
          </span>
        </div>
        <a
          href={exportEsgCsvUrl()}
          download={`commutesync_esg_${day}.csv`}
          className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/50 bg-emerald-600/80 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500"
        >
          <Download className="h-3.5 w-3.5" />
          Employer ESG CSV
        </a>
      </div>

      {/* Animated KPI Cards */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-4 shadow">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Est. CO₂ Saved ({day})</span>
            <Leaf className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-emerald-400">
            <CountUp end={impact.saved_kg || 0} decimals={1} duration={0.9} /> kg
          </div>
          <div className="mt-1 text-[11px] text-slate-400">
            Baseline {impact.baseline_kg} kg → Pooled {impact.pooled_kg} kg
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-4 shadow">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Est. Cars Removed</span>
            <Car className="h-4 w-4 text-sky-400" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-sky-400">
            <CountUp end={impact.cars_removed || 0} duration={0.9} />
          </div>
          <div className="mt-1 text-[11px] text-slate-400">Single shared vehicle counted once</div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-4 shadow">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Trees / Year (Annualized)</span>
            <Trees className="h-4 w-4 text-lime-400" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-lime-400">
            <CountUp end={impact.equivalents?.trees_year_annualized || 0} decimals={1} duration={0.9} />
          </div>
          <div className="mt-1 text-[11px] text-slate-400">
            At {impact.assumptions?.kg_co2_per_tree_year} kg CO₂/tree-yr (3d × 50w)
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-4 shadow">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Petrol Saved ({day})</span>
            <Fuel className="h-4 w-4 text-amber-400" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-amber-400">
            <CountUp end={impact.equivalents?.petrol_litres || 0} decimals={1} duration={0.9} /> L
          </div>
          <div className="mt-1 text-[11px] text-slate-400">
            At {impact.assumptions?.kg_co2_per_litre_petrol} kg CO₂/litre
          </div>
        </div>
      </div>

      {/* Charts + Company Leaderboard */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-4 shadow">
          <h3 className="mb-2 text-sm font-bold text-white">Baseline vs Pooled CO₂ by Tech Park ({day})</h3>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={parkChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} unit=" kg" />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: "12px" }}
                />
                <Legend wrapperStyle={{ fontSize: "11px" }} />
                <Bar dataKey="Baseline" fill="#64748b" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Pooled" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Saved" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-4 shadow">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="flex items-center gap-1.5 text-sm font-bold text-white">
              <Award className="h-4 w-4 text-amber-400" />
              Company ESG Leaderboard ({day})
            </h3>
            <span className="text-[11px] text-slate-400">Sample dataset estimates</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-[11px] uppercase text-slate-400">
                  <th className="py-2">#</th>
                  <th className="py-2">Company</th>
                  <th className="py-2 text-right">Riders</th>
                  <th className="py-2 text-right">Cars Off</th>
                  <th className="py-2 text-right">CO₂ Saved</th>
                </tr>
              </thead>
              <tbody>
                {(impact.leaderboard || []).map((row, idx) => (
                  <tr key={row.company} className="border-b border-slate-800/60 hover:bg-slate-800/40">
                    <td className="py-2 font-bold text-slate-400">{idx + 1}</td>
                    <td className="py-2 font-semibold text-white">{row.company}</td>
                    <td className="py-2 text-right text-slate-300">{row.participants}</td>
                    <td className="py-2 text-right text-sky-300">{row.cars_removed}</td>
                    <td className="py-2 text-right font-bold text-emerald-400">{row.saved_kg} kg</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* What-If Simulator */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-4 shadow">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex-1 min-w-[240px]">
            <h3 className="flex items-center gap-1.5 text-sm font-bold text-white">
              <Sliders className="h-4 w-4 text-sky-400" />
              What-If Adoption Simulator: “If {whatIfPct}% of commuters join”
            </h3>
            <p className="mt-0.5 text-[11px] text-slate-400">
              Slide to project park-wide estimated savings on {day} sample roster.
            </p>
            <input
              type="range"
              min="5"
              max="80"
              step="5"
              value={whatIfPct}
              onChange={(e) => fetchWhatIf(Number(e.target.value))}
              className="mt-2 w-full accent-emerald-500"
            />
          </div>
          {whatIf && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-xl bg-slate-950 px-3 py-2 text-center">
                <div className="text-[10px] text-slate-400">Joining</div>
                <div className="text-sm font-bold text-white">{whatIf.commuters_joining}</div>
              </div>
              <div className="rounded-xl bg-slate-950 px-3 py-2 text-center">
                <div className="text-[10px] text-slate-400">Cars Removed</div>
                <div className="text-sm font-bold text-sky-400">{whatIf.cars_removed}</div>
              </div>
              <div className="rounded-xl bg-slate-950 px-3 py-2 text-center">
                <div className="text-[10px] text-slate-400">Daily CO₂ Saved</div>
                <div className="text-sm font-bold text-emerald-400">{whatIf.daily_saved_kg} kg</div>
              </div>
              <div className="rounded-xl bg-slate-950 px-3 py-2 text-center">
                <div className="text-[10px] text-slate-400">Annual Trees Eq.</div>
                <div className="text-sm font-bold text-lime-400">{whatIf.annual_trees_equivalent}</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
