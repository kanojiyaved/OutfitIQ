"use client";

import { useEffect, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { OutfitCard } from "@/components/OutfitCard/OutfitCard";

interface OutfitData {
  top: any;
  bottom: any;
  shoes: any;
  accessory: any | null;
  total_price: number;
}

interface RecommendResponse {
  outfits: OutfitData[];
  budget_breakdown: Record<string, number>;
  occasion: string;
}

export default function ResultsPage() {
  const params = useSearchParams();
  const router = useRouter();

  const budget   = Number(params.get("budget") || 5000);
  const occasion = params.get("occasion") || "casual";
  const gender   = params.get("gender") || "unisex";
  const prefs    = params.get("prefs") || "";

  const [data, setData] = useState<RecommendResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchRecommendations() {
      setLoading(true);
      setError(null);
      try {
        const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/recommend`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            budget,
            occasion,
            gender,
            style_preferences: prefs ? prefs.split(",") : [],
            max_outfits: 5,
          }),
        });
        if (!res.ok) {
          const err = await res.json();
          throw new Error(err.detail || "Failed to fetch recommendations");
        }
        const json = await res.json();
        setData(json);
      } catch (e: any) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    }

    fetchRecommendations();
  }, [budget, occasion, gender, prefs]);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Top bar */}
      <div className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-2xl mx-auto px-4 py-4 flex items-center justify-between">
          <button
            onClick={() => router.back()}
            className="text-sm text-gray-500 hover:text-gray-900 flex items-center gap-1"
          >
            ← Back
          </button>
          <div className="text-center">
            <p className="font-semibold text-gray-900 capitalize">{occasion} outfits</p>
            <p className="text-xs text-gray-400">Budget: ₹{budget.toLocaleString()}</p>
          </div>
          <div className="w-16" />
        </div>
      </div>

      <div className="max-w-2xl mx-auto px-4 py-6">
        {/* Budget breakdown pills */}
        {data && (
          <div className="flex gap-2 mb-6 overflow-x-auto pb-1">
            {Object.entries(data.budget_breakdown).map(([cat, amount]) => (
              <div
                key={cat}
                className="flex-shrink-0 bg-white border border-gray-200 rounded-full px-4 py-1.5 text-xs"
              >
                <span className="text-gray-500 capitalize">{cat}</span>
                <span className="ml-2 font-semibold text-gray-800">₹{Math.round(amount).toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}

        {/* Loading */}
        {loading && (
          <div className="flex flex-col items-center justify-center py-24 gap-4">
            <div className="w-10 h-10 border-2 border-gray-200 border-t-black rounded-full animate-spin" />
            <p className="text-gray-500 text-sm">Finding your perfect outfits...</p>
          </div>
        )}

        {/* Error */}
        {error && !loading && (
          <div className="bg-red-50 border border-red-200 rounded-2xl p-6 text-center">
            <p className="text-red-600 font-medium mb-2">Couldn't find outfits</p>
            <p className="text-red-500 text-sm mb-4">{error}</p>
            <button
              onClick={() => router.back()}
              className="text-sm text-red-600 underline"
            >
              Try adjusting your budget
            </button>
          </div>
        )}

        {/* Outfit cards */}
        {data && !loading && (
          <div className="space-y-4">
            <p className="text-sm text-gray-500">
              Found {data.outfits.length} outfit{data.outfits.length !== 1 ? "s" : ""} for you
            </p>
            {data.outfits.map((outfit, i) => (
              <OutfitCard key={i} outfit={outfit} rank={i + 1} />
            ))}

            {/* Empty state */}
            {data.outfits.length === 0 && (
              <div className="text-center py-16">
                <p className="text-4xl mb-3">🤔</p>
                <p className="font-medium text-gray-800 mb-1">No outfits found</p>
                <p className="text-sm text-gray-500">Try increasing your budget or changing the occasion</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
