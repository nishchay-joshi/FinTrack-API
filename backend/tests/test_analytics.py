from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

INDIA = ZoneInfo("Asia/Kolkata")


def analytics(user, analytics_range, timezone="Asia/Kolkata"):
    response = user.request(
        "GET",
        "/api/analytics/",
        params={"analytics_range": analytics_range, "timezone": timezone},
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def spend(user, run_sql):
    wallet, category = user.wallet("Cash", 1000), user.category()

    def add(amount, when):
        expense = user.expense(wallet, amount, category).json()["id"]
        run_sql("UPDATE transactions SET timestamp = :ts WHERE id = :id", ts=when, id=expense)

    return add


def midnight(days_ago):
    day = datetime.now(INDIA).date() - timedelta(days=days_ago)
    return datetime.combine(day, time(0, 1), tzinfo=INDIA)


@pytest.mark.parametrize("name,days", [("7d", 7), ("30d", 30), ("90d", 90), ("1y", 365)])
def test_range_includes_its_whole_first_day_and_nothing_earlier(user, spend, name, days):
    spend(10, midnight(days - 1))
    spend(99, midnight(days))
    data = analytics(user, name)
    assert data["income_vs_expense"][0]["expense"] == 10
    assert sum(b["expense"] for b in data["income_vs_expense"]) == 10
    assert data["category_breakdown"][0]["amount"] == 10
    assert data["insights"]["expense_transaction_count"] == 1


def test_early_morning_spending_belongs_to_the_local_day(user, spend):
    # 00:01 in India is still the previous day in UTC.
    spend(10, midnight(2))
    data = analytics(user, "7d")
    assert data["income_vs_expense"][4]["expense"] == 10
    assert data["insights"]["most_active_spending_day"]["day"] == str(midnight(2).date())


def test_empty_and_invalid(user):
    assert analytics(user, "30d", "UTC")["summary"]["savings_rate"] == 0
    for timezone in ("Nowhere/Land", "../../etc/passwd"):
        response = user.request("GET", "/api/analytics/", params={"timezone": timezone})
        assert response.status_code == 422
