import React, { useState } from "react";
import { Calendar, Search, ShieldCheck, SlidersHorizontal } from "lucide-react";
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
  const { day, dataset, filters, offices, commuters, setDay, setFilter, resetDemo, searchPlaces } =
    useCommuteStore();
  const [query, setQuery] = useState("");
  const [places, setPlaces] = useState([]);
  const [showMore, setShowMore] = useState(false);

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
    <div className="relative flex flex-wrap items-center justify-between gap-2.5 rounded-2xl border border-slate-800 bg-slate-900/90 px-3.5 py-2.5 shadow-lg">
      {/* Left: Day Selector & Active Commuters */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="flex items-center gap-1 text-xs font-medium text-slate-400">
          <Calendar className="h-3.5 w-3.5 text-sky-400" />
          Day:
        </span>
        <div className="flex rounded-xl border border-slate-800 bg-slate-950 p-0.5">
          {DAYS.map((d) => (
            <button
              key={d}
              onClick={() => setDay(d)}
              className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                day === d
                  ? "bg-sky-500 text-slate-950 shadow"
                  : "text-slate-300 hover:bg-slate-800"
              }`}
            >
              {d}
            </button>
          ))}
        </div>
        <span className="rounded-lg bg-slate-800/80 px-2.5 py-1 text-xs text-slate-300">
          <strong className="text-emerald-400">{inOfficeCount}</strong> commuting
        </span>
      </div>

      {/* Right: Core Filters & Area Search */}
      <div className="flex flex-wrap items-center gap-2">
        <select
          value={filters.park}
          onChange={(e) => setFilter("park", e.target.value)}
          aria-label="Filter by tech park"
          className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
        >
          <option value="">All Tech Parks</option>
          {offices.map((o) => (
            <option key={o.id} value={o.id}>
              {o.name}
            </option>
          ))}
        </select>

        <select
          value={filters.company}
          onChange={(e) => setFilter("company", e.target.value)}
          aria-label="Filter by company"
          className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
        >
          <option value="">All Companies</option>
          {COMPANIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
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

        {/* Secondary options popover (Vehicle & Dataset Size) */}
        <div className="relative">
          <button
            type="button"
            onClick={() => setShowMore((v) => !v)}
            className={`flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
              showMore || filters.vehicle || dataset === "sample24"
                ? "border-sky-500/60 bg-sky-950/50 text-sky-200"
                : "border-slate-700 bg-slate-950 text-slate-300 hover:bg-slate-800"
            }`}
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            More
          </button>

          {showMore && (
            <div className="absolute right-0 top-10 z-[1300] w-60 space-y-3 rounded-xl border border-slate-700 bg-slate-900 p-3 text-xs shadow-2xl">
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-400">Vehicle Type</label>
                <select
                  value={filters.vehicle}
                  onChange={(e) => setFilter("vehicle", e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200"
                >
                  <option value="">All Vehicles</option>
                  <option value="car">Car Drivers</option>
                  <option value="bike">Two-Wheeler (1 seat)</option>
                  <option value="none">Looking for Ride</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-400">Sample Dataset</label>
                <div className="grid grid-cols-2 gap-1 rounded-lg border border-slate-800 bg-slate-950 p-0.5">
                  <button
                    type="button"
                    onClick={() => {
                      resetDemo("300");
                      setShowMore(false);
                    }}
                    className={`rounded-md py-1 font-medium ${
                      dataset === "300" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
                    }`}
                  >
                    300 People
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      resetDemo("sample24");
                      setShowMore(false);
                    }}
                    className={`rounded-md py-1 font-medium ${
                      dataset === "sample24" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-white"
                    }`}
                  >
                    24 Core Set
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Location Search */}
        <form onSubmit={handleSearch} className="relative flex items-center">
          <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search area..."
            className="w-40 rounded-lg border border-slate-700 bg-slate-950 py-1.5 pl-8 pr-2.5 text-xs text-slate-200 placeholder-slate-500 focus:border-sky-500 focus:outline-none sm:w-48"
          />
          {places.length > 0 && (
            <div className="absolute right-0 top-9 z-[1300] w-64 rounded-xl border border-slate-700 bg-slate-900 p-1.5 shadow-2xl">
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
