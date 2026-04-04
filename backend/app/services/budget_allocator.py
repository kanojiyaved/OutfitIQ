"""
budget_allocator.py
Splits a total budget across outfit categories (top, bottom, shoes, accessory)
based on occasion weights and user preferences.
"""

from dataclasses import dataclass
from typing import Dict, Optional


# Category weight profiles by occasion
OCCASION_WEIGHTS: Dict[str, Dict[str, float]] = {
    "formal": {
        "top":       0.30,   # shirt / blazer
        "bottom":    0.30,   # trousers / skirt
        "shoes":     0.25,
        "accessory": 0.15,
    },
    "casual": {
        "top":       0.35,
        "bottom":    0.30,
        "shoes":     0.20,
        "accessory": 0.15,
    },
    "sport": {
        "top":       0.30,
        "bottom":    0.25,
        "shoes":     0.40,   # sport shoes are premium
        "accessory": 0.05,
    },
    "party": {
        "top":       0.35,
        "bottom":    0.30,
        "shoes":     0.20,
        "accessory": 0.15,
    },
    "beach": {
        "top":       0.25,
        "bottom":    0.30,
        "shoes":     0.20,
        "accessory": 0.25,
    },
}

CATEGORIES = ["top", "bottom", "shoes", "accessory"]


@dataclass
class BudgetAllocation:
    top: float
    bottom: float
    shoes: float
    accessory: float
    total: float
    occasion: str

    def to_dict(self) -> Dict[str, float]:
        return {
            "top": round(self.top, 2),
            "bottom": round(self.bottom, 2),
            "shoes": round(self.shoes, 2),
            "accessory": round(self.accessory, 2),
        }


def allocate_budget(
    total_budget: float,
    occasion: str,
    user_overrides: Optional[Dict[str, float]] = None,
    buffer_pct: float = 0.05,
) -> BudgetAllocation:
    """
    Allocate a total budget across outfit categories.

    Args:
        total_budget: Total INR / USD budget.
        occasion: One of 'formal', 'casual', 'sport', 'party', 'beach'.
        user_overrides: Optional per-category weight overrides (0-1 range).
        buffer_pct: Fraction to hold back as a 10% flex buffer.

    Returns:
        BudgetAllocation with per-category amounts.
    """
    if total_budget <= 0:
        raise ValueError("Budget must be positive")

    occasion = occasion.lower()
    weights = dict(OCCASION_WEIGHTS.get(occasion, OCCASION_WEIGHTS["casual"]))

    # Apply user overrides and renormalize
    if user_overrides:
        for cat, w in user_overrides.items():
            if cat in weights:
                weights[cat] = max(0.0, float(w))
        total_w = sum(weights.values())
        if total_w > 0:
            weights = {k: v / total_w for k, v in weights.items()}

    # Reserve a small buffer so we never exactly max out the budget
    spendable = total_budget * (1 - buffer_pct)

    allocation = {cat: round(spendable * weights[cat], 2) for cat in CATEGORIES}

    return BudgetAllocation(
        top=allocation["top"],
        bottom=allocation["bottom"],
        shoes=allocation["shoes"],
        accessory=allocation["accessory"],
        total=total_budget,
        occasion=occasion,
    )


def rebalance_allocation(
    allocation: BudgetAllocation,
    overspent_category: str,
    overspend_amount: float,
) -> BudgetAllocation:
    """
    If the cheapest available product in a category still exceeds its budget,
    redistribute the shortfall proportionally from other categories.
    """
    cats = [c for c in CATEGORIES if c != overspent_category]
    current = allocation.to_dict()
    current[overspent_category] += overspend_amount

    # Take proportionally from remaining categories
    remaining_budget = sum(current[c] for c in cats)
    if remaining_budget <= 0:
        return allocation  # Can't rebalance

    deficit = overspend_amount
    for cat in cats:
        proportion = current[cat] / remaining_budget
        current[cat] = max(0, current[cat] - deficit * proportion)

    return BudgetAllocation(
        top=current["top"],
        bottom=current["bottom"],
        shoes=current["shoes"],
        accessory=current["accessory"],
        total=allocation.total,
        occasion=allocation.occasion,
    )
