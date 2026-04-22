"""KDP paperback pricing calculator."""
from .rates    import InkType, TrimClass, MARKETPLACES, printing_cost
from .royalty  import (
    PriceBreakdown,
    royalty_per_unit,
    minimum_list_price,
    recommend_price,
)

__all__ = [
    "InkType", "TrimClass", "MARKETPLACES", "printing_cost",
    "PriceBreakdown", "royalty_per_unit", "minimum_list_price", "recommend_price",
]
__version__ = "0.1.0"
