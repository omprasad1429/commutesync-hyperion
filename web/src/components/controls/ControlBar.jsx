import React, { useState } from "react";
import { Building2, Calendar, Filter, Search, ShieldCheck, Users } from "lucide-react";
import { useCommuteStore } from "../../store/useCommuteStore";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"];
const COMPANIES = [
  "Nimbus Labs",
  "Orbit Systems",
  "Veda Analytics",
  "Kaveri Software",
  "Zenith Cloud",
  "Lumen Fintech",
];

export default function ControlBar({ onFlyTo }) {
  const { day, dataset, filters, offices, commuters, setDay, setFilter, resetDemo, selectCommuter, searchPlaces } =
    useCommuteStore();
  const [query, setQuery] = useState("");
  const [places, setPlaces] = useState([]);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) {
      setPlaces([]);
      return;
    }
    const res = await searchPlaces(query);
    setPlaces(res);
  };

  const inOfficeCount = commuters.filter((c) => c.in_office_today).length;

  return (
    <div className="flex flex-col gap-2.5 rounded-2xl border border-slate-800 bg-slate-900/90 p-3 shadow-lg">
      {/* Row 1: Mon-Fri Day Slider + Dataset Switcher + Scenario Shortcuts */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
            <Calendar className="h-3.5 w-3.5 text-sky-400" />
            Hybrid Day:
          </span>
          <div className="flex rounded-xl border border-slate-800 bg-slate-950 p-1">
            {DAYS.map((d) => (
              <button
                key={d}
                onClick={() => setDay(d)}
                className={`rounded-lg px-3 py-1 text-xs font-semibold transition ${
                  day === d
                    ? "bg-sky-500 text-slate-950 shadow"
                    : "text-slate-300 hover:bg-slate-800"
                }`}
              >
                {d}
                {d === "Thu" ? " ⚡" : ""}
              </button>
            ))}
          </div>
          <span className="rounded-lg bg-slate-800/80 px-2.5 py-1 text-xs text-slate-300">
            <strong className="text-emerald-400">{inOfficeCount}</strong> / {commuters.length} in office
          </span>
        </div>

        {/* Dataset Switcher + Built-in Demo Scenario Jumpers */}
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center rounded-xl border border-slate-800 bg-slate-950 p-0.5 text-xs">
            <button
              onClick={() => resetDemo("300")}
              className={`rounded-lg px-2.5 py-1 font-medium transition ${
                dataset === "300" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
              }`}
            >
              300 Commuters
            </button>
            <button
              onClick={() => resetDemo("sample24")}
              className={`rounded-lg px-2.5 py-1 font-medium transition ${
                dataset === "sample24" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
              }`}
            >
              24 Sample Scenarios
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-1">
            <button
              onClick={() => selectCommuter("E006")}
              className="rounded-lg border border-emerald-500/40 bg-emerald-950/60 px-2 py-1 text-[11px] font-medium text-emerald-300 hover:bg-emerald-900/70"
            >
              E006 Hero Match
            </button>
            <button
              onClick={() => selectCommuter("E024")}
              className="rounded-lg border border-amber-500/40 bg-amber-950/60 px-2 py-1 text-[11px] font-medium text-amber-300 hover:bg-amber-900/70"
            >
              E024 No-Match
            </button>
            <button
              onClick={() => selectCommuter("E010")}
              className="rounded-lg border border-sky-500/40 bg-sky-950/60 px-2 py-1 text-[11px] font-medium text-sky-300 hover:bg-sky-900/70"
            >
              E010 Manyata
            </button>
          </div>
        </div>
      </div>

      {/* Row 2: Filters & Nominatim Search */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="flex items-center gap-1 text-xs text-slate-400">
          <Filter className="h-3.5 w-3.5" />
        </div>

        <select
          value={filters.park}
          onChange={(e) => setFilter("park", e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
        >
          <option value="">All Tech Parks (4)</option>
          {offices.map((o) => (
            <option key={o.id} value={o.id}>
              {o.id} — {o.name}
            </option>
          ))}
        </select>

        <select
          value={filters.company}
          onChange={(e) => setFilter("company", e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
        >
          <option value="">All Companies (6)</option>
          {COMPANIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>

        <select
          value={filters.vehicle}
          onChange={(e) => setFilter("vehicle", e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
        >
          <option value="">All Vehicles</option>
          <option value="car">Car Drivers</option>
          <option value="bike">Bike (1 pillion)</option>
          <option value="none">Riders (No vehicle)</option>
        </select>

        <button
          onClick={() => setFilter("womenOnly", !filters.womenOnly)}
          className={`flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
            filters.womenOnly
              ? "border-pink-400 bg-pink-950/70 text-pink-200"
              : "border-slate-700 bg-slate-950 text-slate-300 hover:bg-slate-800"
          }`}
        >
          <ShieldCheck className="h-3.5 w-3.5" />
          Women-Only
        </button>

        <form onSubmit={handleSearch} className="relative ml-auto flex items-center">
          <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search area (Bellandur, Hebbal...)"
            className="w-56 rounded-lg border border-slate-700 bg-slate-950 py-1.5 pl-8 pr-3 text-xs text-slate-200 placeholder-slate-500 focus:border-sky-500 focus:outline-none"
          />
          {places.length > 0 && (
            <div className="absolute right-0 top-9 z-[1200] w-72 rounded-xl border border-slate-700 bg-slate-900 p-1.5 shadow-2xl">
              {places.map((p, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => {
                    onFlyTo({ lat: p.lat, lon: p.lon, zoom: 14 });
                    setPlaces([]);
                    setQuery(p.name.split(",")[0]);
                  }}
                  className="block w-full truncate rounded-lg px-2.5 py-1.5 text-left text-xs text-slate-200 hover:bg-slate-800"
                >
                  📍 {p.name}
                </button>
              ))}
            </div>
          )}
        </form>
      </div>
    </div>
  );
}
