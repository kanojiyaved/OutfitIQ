import pytest
from app.services.recommendation_engine import (
    Product, filter_products, colors_harmonize, ContentBasedRanker
)

MOCK_PRODUCTS = [
    {
        "_id": "1", "name": "White Linen Shirt", "brand": "Zara",
        "category": "top", "price": 1499.0, "currency": "INR",
        "occasions": ["casual", "formal"], "style_tags": ["minimal", "classic"],
        "colors": ["white"], "gender": "male", "image_url": "", "buy_url": "",
        "rating": 4.2, "embedding": None,
    },
    {
        "_id": "2", "name": "Black Slim Jeans", "brand": "H&M",
        "category": "bottom", "price": 1299.0, "currency": "INR",
        "occasions": ["casual"], "style_tags": ["slim", "classic"],
        "colors": ["black"], "gender": "unisex", "image_url": "", "buy_url": "",
        "rating": 3.8, "embedding": None,
    },
]

def test_filter_by_budget():
    products = [Product(p) for p in MOCK_PRODUCTS]
    tops = filter_products(products, "top", 2000, "casual")
    assert len(tops) == 1
    assert tops[0].name == "White Linen Shirt"

def test_filter_exceeds_budget():
    products = [Product(p) for p in MOCK_PRODUCTS]
    result = filter_products(products, "top", 500, "casual")
    assert result == []

def test_color_harmony():
    assert colors_harmonize(["white"], ["black"]) is True
    assert colors_harmonize(["navy"], ["beige"]) is True

def test_ranker_fallback():
    products = [Product(p) for p in MOCK_PRODUCTS]
    ranker = ContentBasedRanker(model_path="nonexistent.pkl")
    tops = [p for p in products if p.category == "top"]
    ranked = ranker.rank(tops, ["casual", "minimal"])
    assert len(ranked) == 1
    assert ranked[0][0].name == "White Linen Shirt"
