"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

// ─── Types ────────────────────────────────────────────────────────────────────
type Occasion = "casual" | "formal" | "sport" | "party" | "beach";
type Gender   = "male" | "female" | "unisex";

interface WizardState {
  budget: number;
  occasion: Occasion | "";
  gender: Gender;
  stylePrefs: string[];
}

const OCCASIONS = [
  { id: "casual", label: "Casual",  emoji: "👕", desc: "Everyday comfort" },
  { id: "formal", label: "Formal",  emoji: "👔", desc: "Work & meetings" },
  { id: "sport",  label: "Sport",   emoji: "⚡", desc: "Active & gym" },
  { id: "party",  label: "Party",   emoji: "🎉", desc: "Nights out" },
  { id: "beach",  label: "Beach",   emoji: "🏖️", desc: "Sun & sand" },
] as const;

const STYLE_TAGS = [
  "Minimalist", "Streetwear", "Preppy", "Boho", "Vintage",
  "Athleisure", "Maximalist", "Classic", "Edgy", "Romantic",
];

const BUDGET_PRESETS = [1000, 2500, 5000, 10000, 20000];

// ─── Step components ──────────────────────────────────────────────────────────

function BudgetStep({
  value, onChange,
}: {
  value: number;
  onChange: (v: number) => void;
}) {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <p className="text-sm text-gray-500 mb-1">Quick select</p>
        <div className="flex gap-2 flex-wrap">
          {BUDGET_PRESETS.map((b) => (
            <button
              key={b}
              onClick={() => onChange(b)}
              className={`px-4 py-2 rounded-full text-sm font-medium border transition-all
                ${value === b
                  ? "bg-black text-white border-black"
                  : "bg-white text-gray-700 border-gray-200 hover:border-gray-400"
                }`}
            >
              ₹{b.toLocaleString()}
            </button>
          ))}
        </div>
      </div>

      <div>
        <p className="text-sm text-gray-500 mb-2">Or enter exact amount</p>
        <div className="relative">
          <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400 font-medium">₹</span>
          <input
            type="number"
            value={value}
            min={500}
            max={200000}
            onChange={(e) => onChange(Number(e.target.value))}
            className="w-full pl-10 pr-4 py-3 border border-gray-200 rounded-xl text-lg font-medium
                       focus:outline-none focus:ring-2 focus:ring-black/10 focus:border-black"
          />
        </div>
        <p className="text-xs text-gray-400 mt-2">
          Budget will be split: ~35% top · 30% bottom · 25% shoes · 10% accessory
        </p>
      </div>

      {/* Budget bar visualization */}
      <div className="space-y-2">
        {[
          { label: "Top",       pct: 35, color: "bg-violet-500" },
          { label: "Bottom",    pct: 30, color: "bg-blue-500"   },
          { label: "Shoes",     pct: 25, color: "bg-emerald-500" },
          { label: "Accessory", pct: 10, color: "bg-amber-500"  },
        ].map(({ label, pct, color }) => (
          <div key={label} className="flex items-center gap-3 text-sm">
            <span className="w-20 text-gray-500">{label}</span>
            <div className="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
              <div
                className={`h-full ${color} rounded-full`}
                style={{ width: `${pct}%` }}
              />
            </div>
            <span className="w-16 text-right text-gray-700 font-medium">
              ₹{Math.round(value * pct / 100).toLocaleString()}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}


function OccasionStep({
  value, onChange,
}: {
  value: string;
  onChange: (v: Occasion) => void;
}) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
      {OCCASIONS.map((o) => (
        <button
          key={o.id}
          onClick={() => onChange(o.id as Occasion)}
          className={`flex flex-col items-center gap-2 p-5 rounded-2xl border-2 transition-all
            ${value === o.id
              ? "border-black bg-black text-white shadow-lg scale-[1.02]"
              : "border-gray-200 bg-white hover:border-gray-300 hover:shadow-sm"
            }`}
        >
          <span className="text-3xl">{o.emoji}</span>
          <span className="font-semibold text-sm">{o.label}</span>
          <span className={`text-xs ${value === o.id ? "text-gray-300" : "text-gray-400"}`}>
            {o.desc}
          </span>
        </button>
      ))}
    </div>
  );
}


function StyleStep({
  gender,
  onGenderChange,
  prefs,
  onPrefsChange,
}: {
  gender: Gender;
  onGenderChange: (g: Gender) => void;
  prefs: string[];
  onPrefsChange: (p: string[]) => void;
}) {
  const toggle = (tag: string) => {
    onPrefsChange(
      prefs.includes(tag) ? prefs.filter((t) => t !== tag) : [...prefs, tag]
    );
  };

  return (
    <div className="flex flex-col gap-6">
      {/* Gender */}
      <div>
        <p className="text-sm text-gray-500 mb-2">I am shopping for</p>
        <div className="flex gap-2">
          {(["male", "female", "unisex"] as Gender[]).map((g) => (
            <button
              key={g}
              onClick={() => onGenderChange(g)}
              className={`flex-1 py-2.5 rounded-xl text-sm font-medium border capitalize transition-all
                ${gender === g
                  ? "bg-black text-white border-black"
                  : "bg-white text-gray-700 border-gray-200 hover:border-gray-400"
                }`}
            >
              {g === "unisex" ? "Everyone" : g}
            </button>
          ))}
        </div>
      </div>

      {/* Style prefs */}
      <div>
        <p className="text-sm text-gray-500 mb-2">Style vibe (pick any)</p>
        <div className="flex flex-wrap gap-2">
          {STYLE_TAGS.map((tag) => (
            <button
              key={tag}
              onClick={() => toggle(tag)}
              className={`px-4 py-2 rounded-full text-sm border transition-all
                ${prefs.includes(tag)
                  ? "bg-black text-white border-black"
                  : "bg-white text-gray-700 border-gray-200 hover:border-gray-300"
                }`}
            >
              {tag}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}


// ─── Main Wizard Component ────────────────────────────────────────────────────

const STEPS = ["Budget", "Occasion", "Style"];

export default function OutfitWizard() {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [state, setState] = useState<WizardState>({
    budget: 5000,
    occasion: "",
    gender: "unisex",
    stylePrefs: [],
  });

  const canNext =
    step === 0 ? state.budget >= 500 :
    step === 1 ? state.occasion !== "" :
    true;

  async function handleSubmit() {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        budget:   String(state.budget),
        occasion: state.occasion,
        gender:   state.gender,
        prefs:    state.stylePrefs.join(","),
      });
      router.push(`/results?${params.toString()}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-white flex items-center justify-center p-4">
      <div className="w-full max-w-xl bg-white rounded-3xl shadow-xl shadow-black/5 overflow-hidden">

        {/* Header */}
        <div className="px-8 pt-8 pb-6 border-b border-gray-100">
          <div className="flex items-center gap-3 mb-4">
            <span className="text-2xl">✨</span>
            <h1 className="text-xl font-semibold text-gray-900">Smart Outfit</h1>
          </div>

          {/* Progress */}
          <div className="flex gap-2 mb-4">
            {STEPS.map((s, i) => (
              <div key={s} className="flex-1">
                <div
                  className={`h-1 rounded-full transition-all duration-300
                    ${i <= step ? "bg-black" : "bg-gray-200"}`}
                />
                <p className={`text-xs mt-1.5 ${i === step ? "text-black font-medium" : "text-gray-400"}`}>
                  {s}
                </p>
              </div>
            ))}
          </div>

          <h2 className="text-lg font-medium text-gray-900">
            {step === 0 && "What's your budget?"}
            {step === 1 && "Pick your occasion"}
            {step === 2 && "Your style, your rules"}
          </h2>
        </div>

        {/* Step content */}
        <div className="px-8 py-6">
          {step === 0 && (
            <BudgetStep
              value={state.budget}
              onChange={(budget) => setState((s) => ({ ...s, budget }))}
            />
          )}
          {step === 1 && (
            <OccasionStep
              value={state.occasion}
              onChange={(occasion) => setState((s) => ({ ...s, occasion }))}
            />
          )}
          {step === 2 && (
            <StyleStep
              gender={state.gender}
              onGenderChange={(gender) => setState((s) => ({ ...s, gender }))}
              prefs={state.stylePrefs}
              onPrefsChange={(stylePrefs) => setState((s) => ({ ...s, stylePrefs }))}
            />
          )}
        </div>

        {/* Footer */}
        <div className="px-8 pb-8 flex gap-3">
          {step > 0 && (
            <button
              onClick={() => setStep((s) => s - 1)}
              className="flex-1 py-3 rounded-xl border border-gray-200 text-gray-700 font-medium hover:bg-gray-50 transition-colors"
            >
              Back
            </button>
          )}
          {step < STEPS.length - 1 ? (
            <button
              onClick={() => setStep((s) => s + 1)}
              disabled={!canNext}
              className={`flex-1 py-3 rounded-xl font-medium transition-all
                ${canNext
                  ? "bg-black text-white hover:bg-gray-900 active:scale-[0.98]"
                  : "bg-gray-100 text-gray-400 cursor-not-allowed"
                }`}
            >
              Continue
            </button>
          ) : (
            <button
              onClick={handleSubmit}
              disabled={loading}
              className="flex-1 py-3 rounded-xl bg-black text-white font-medium hover:bg-gray-900 active:scale-[0.98] transition-all disabled:opacity-60"
            >
              {loading ? "Finding outfits..." : "Find My Outfit ✨"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
