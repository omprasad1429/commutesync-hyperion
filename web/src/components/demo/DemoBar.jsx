import React from "react";
import { WifiOff } from "lucide-react";
import { useCommuteStore } from "../../store/useCommuteStore";

export default function DemoBar() {
  const { routingStatus } = useCommuteStore();

  if (!routingStatus?.degraded) {
    return null;
  }

  return (
    <div className="flex items-center justify-between gap-2 rounded-xl border border-amber-500/40 bg-amber-950/50 px-3.5 py-2 text-xs text-amber-200">
      <div className="flex items-center gap-2">
        <WifiOff className="h-4 w-4 text-amber-400" />
        <span>
          <strong>Offline Routing Fallback:</strong> {routingStatus.message}
        </span>
      </div>
      <span className="rounded-md bg-amber-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase">
        Cached Routes
      </span>
    </div>
  );
}
