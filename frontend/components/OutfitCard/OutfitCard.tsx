"use client";

import { useState } from "react";
import Image from "next/image";

interface ProductData {
  id: string;
  name: string;
  brand: string;
  price: number;
  image_url: string;
  buy_url: string;
  rating: number;
  colors: string[];
  style_tags: string[];
}

interface OutfitData {
  top: ProductData;
  bottom: ProductData;
  shoes: ProductData;
  accessory: ProductData | null;
  total_price: number;
}

const CATEGORY_ICONS: Record<string, string> = {
  top:       "👕",
  bottom:    "👖",
  shoes:     "👟",
  accessory: "⌚",
};

function StarRating({ rating }: { rating: number }) {
  const stars = Math.round(rating);
  return (
    <span className="text-amber-400 text-xs tracking-tighter">
      {"★".repeat(stars)}{"☆".repeat(5 - stars)}
      <span className="text-gray-400 ml-1">{rating.toFixed(1)}</span>
    </span>
  );
}

function ProductChip({
  product,
  category,
}: {
  product: ProductData;
  category: string;
}) {
  return (
    <div className="flex items-center gap-3 p-3 rounded-xl bg-gray-50 hover:bg-gray-100 transition-colors group">
      <div className="relative w-14 h-14 rounded-lg overflow-hidden bg-gray-200 flex-shrink-0">
        {product.image_url ? (
          <Image
            src={product.image_url}
            alt={product.name}
            fill
            className="object-cover"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-2xl">
            {CATEGORY_ICONS[category]}
          </div>
        )}
      </div>

      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-1.5 mb-0.5">
          <span className="text-xs text-gray-400 uppercase tracking-wide font-medium">
            {category}
          </span>
          <span className="text-xs text-gray-300">·</span>
          <span className="text-xs text-gray-500">{product.brand}</span>
        </div>
        <p className="text-sm font-medium text-gray-900 truncate">{product.name}</p>
        <div className="flex items-center gap-2 mt-0.5">
          <StarRating rating={product.rating} />
        </div>
      </div>

      <div className="text-right flex-shrink-0">
        <p className="text-sm font-semibold text-gray-900">
          ₹{product.price.toLocaleString()}
        </p>
        <a
          href={product.buy_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-xs text-blue-600 hover:text-blue-800 font-medium mt-0.5 block
                     opacity-0 group-hover:opacity-100 transition-opacity"
        >
          Buy →
        </a>
      </div>
    </div>
  );
}


export function OutfitCard({
  outfit,
  rank,
}: {
  outfit: OutfitData;
  rank: number;
}) {
  const [expanded, setExpanded] = useState(rank === 1);
  const items = [
    { key: "top",       data: outfit.top },
    { key: "bottom",    data: outfit.bottom },
    { key: "shoes",     data: outfit.shoes },
    { key: "accessory", data: outfit.accessory },
  ].filter((i): i is { key: string; data: ProductData } => i.data !== null);

  return (
    <div className="bg-white rounded-2xl border border-gray-200 overflow-hidden shadow-sm hover:shadow-md transition-shadow">
      {/* Card header */}
      <div
        className="flex items-center justify-between p-5 cursor-pointer"
        onClick={() => setExpanded((e) => !e)}
      >
        <div className="flex items-center gap-3">
          <span className="w-8 h-8 bg-black text-white text-sm font-bold rounded-full flex items-center justify-center">
            {rank}
          </span>
          <div>
            <p className="font-semibold text-gray-900 text-sm">Outfit #{rank}</p>
            <p className="text-xs text-gray-400">{items.length} pieces</p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="text-right">
            <p className="text-xs text-gray-400">Total</p>
            <p className="font-bold text-gray-900">₹{outfit.total_price.toLocaleString()}</p>
          </div>
          <span
            className={`text-gray-400 transition-transform duration-200 ${expanded ? "rotate-180" : ""}`}
          >
            ▼
          </span>
        </div>
      </div>

      {/* Expanded content */}
      {expanded && (
        <div className="px-5 pb-5 space-y-2 border-t border-gray-100 pt-4">
          {items.map(({ key, data }) => (
            <ProductChip key={key} product={data} category={key} />
          ))}

          {/* Buy all button */}
          <div className="pt-2">
            <div className="flex gap-2">
              {items.map(({ key, data }) => (
                <a
                  key={key}
                  href={data.buy_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex-1 py-2 text-center text-xs font-medium border border-gray-200
                             rounded-lg hover:bg-gray-50 hover:border-gray-400 transition-colors text-gray-700 capitalize"
                >
                  {key}
                </a>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
