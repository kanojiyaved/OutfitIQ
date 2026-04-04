const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function getRecommendations(payload: {
  budget: number;
  occasion: string;
  gender: string;
  style_preferences: string[];
  max_outfits?: number;
}) {
  const res = await fetch(`${BASE_URL}/api/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ max_outfits: 5, ...payload }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(err.detail || "Failed to fetch recommendations");
  }
  return res.json();
}

export async function getOccasions() {
  const res = await fetch(`${BASE_URL}/api/occasions`);
  return res.json();
}
