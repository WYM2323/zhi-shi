from diet_manager.food_db import COMMON_FOODS, seed
from diet_manager.db import Store


def test_seed_populates():
    store = Store(":memory:")
    n = seed(store)
    assert n == len(COMMON_FOODS)
    assert len(store.list_foods()) == len(COMMON_FOODS)


def test_common_foods_have_keys():
    for f in COMMON_FOODS:
        for k in ("name", "calories", "protein", "fat", "carb", "mass", "per"):
            assert k in f
