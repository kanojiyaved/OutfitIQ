import pytest
from app.services.budget_allocator import allocate_budget, rebalance_allocation

def test_basic_allocation():
    alloc = allocate_budget(5000, "casual")
    total = alloc.top + alloc.bottom + alloc.shoes + alloc.accessory
    assert total <= 5000
    assert alloc.top > 0
    assert alloc.shoes > 0

def test_formal_weights():
    alloc = allocate_budget(10000, "formal")
    # Formal: top and bottom should be roughly equal
    assert abs(alloc.top - alloc.bottom) < 500

def test_sport_shoes_heavy():
    alloc = allocate_budget(5000, "sport")
    # Sport: shoes should be the biggest allocation
    assert alloc.shoes >= alloc.top
    assert alloc.shoes >= alloc.bottom

def test_invalid_budget():
    with pytest.raises(ValueError):
        allocate_budget(-100, "casual")

def test_rebalance():
    alloc = allocate_budget(5000, "casual")
    rebalanced = rebalance_allocation(alloc, "shoes", 500)
    # Total should remain bounded
    new_total = rebalanced.top + rebalanced.bottom + rebalanced.shoes + rebalanced.accessory
    assert new_total <= 5100  # small tolerance
