from concurrent.futures import ThreadPoolExecutor

import pytest


def at_once(times, action):
    with ThreadPoolExecutor(times) as pool:
        return list(pool.map(lambda _: action(), range(times)))


def transactions(user):
    return user.request("GET", "/api/transaction/").json()


def test_simultaneous_incomes_all_count(user):
    wallet = user.wallet("Cash")
    responses = at_once(20, lambda: user.income(wallet, 10))
    assert {r.status_code for r in responses} == {201}
    assert user.balance(wallet) == 200


def test_the_same_money_cannot_be_spent_twice(user):
    wallet, category = user.wallet("Cash", 100), user.category()
    codes = [r.status_code for r in at_once(5, lambda: user.expense(wallet, 100, category))]
    assert sorted(codes) == [201, 400, 400, 400, 400]
    assert user.balance(wallet) == 0


def test_opposite_transfers_do_not_deadlock(user):
    a, b = user.wallet("A", 100), user.wallet("B", 100)
    with ThreadPoolExecutor(10) as pool:
        codes = list(pool.map(
            lambda i: user.transfer(*((a, b) if i % 2 else (b, a)), 5).status_code, range(20)
        ))
    assert set(codes) == {201}
    assert (user.balance(a), user.balance(b)) == (100, 100)


def test_deleting_one_transfer_twice_at_once_reverses_it_once(user):
    a, b = user.wallet("A", 100), user.wallet("B")
    ids = [t["id"] for t in user.transfer(a, b, 40).json()]
    with ThreadPoolExecutor(4) as pool:
        codes = list(pool.map(
            lambda i: user.request("DELETE", f"/api/transaction/{i}").status_code, ids * 2
        ))
    assert sorted(codes) == [204, 404, 404, 404]
    assert (user.balance(a), user.balance(b)) == (100, 0)


def test_amounts_are_exact(user):
    wallet, category = user.wallet("Cash", 0.3), user.category()
    for _ in range(3):
        assert user.expense(wallet, 0.1, category).status_code == 201
    assert user.balance(wallet) == 0


@pytest.mark.parametrize("amount", ["0", "-1", "0.001", "1e999", "NaN", "99999999999", "null"])
def test_invalid_amounts_are_rejected(user, amount):
    wallet = user.wallet("Cash")
    body = f'{{"wallet_id": {wallet}, "amount": {amount}, "transaction_type": "income"}}'
    assert user.request("POST", "/api/transaction/", content=body).status_code == 422


def test_editing_an_expense_adjusts_the_balance(user):
    wallet, category = user.wallet("Cash", 100), user.category()
    expense = user.expense(wallet, 20, category).json()["id"]
    path = f"/api/transaction/{expense}"
    assert user.request("PATCH", path, json={"amount": 100}).status_code == 200
    assert user.balance(wallet) == 0
    assert user.request("PATCH", path, json={"amount": 100.01}).status_code == 400
    assert user.balance(wallet) == 0
    assert user.request("PATCH", path, json={"transaction_type": "income"}).status_code == 200
    assert user.balance(wallet) == 200.0


def test_income_already_spent_cannot_be_taken_back(user):
    a, b, category = user.wallet("A"), user.wallet("B"), user.category()
    income = user.income(a, 100).json()["id"]
    user.expense(a, 60, category)
    path = f"/api/transaction/{income}"

    assert user.request("PATCH", path, json={"amount": 59}).status_code == 400
    assert user.request("PATCH", path, json={"wallet_id": b}).status_code == 400
    assert user.request("DELETE", path).status_code == 400
    assert (user.balance(a), user.balance(b)) == (40, 0)
    assert user.request("PATCH", path, json={"amount": 60}).status_code == 200
    assert user.balance(a) == 0


def test_an_already_negative_wallet_can_be_topped_up(user, run_sql):
    wallet = user.wallet("Cash")
    run_sql("UPDATE wallets SET balance = -50 WHERE id = :id", id=wallet)
    assert user.income(wallet, 10).status_code == 201
    assert user.balance(wallet) == -40


def test_transfer_rows_show_direction_and_cannot_be_edited(user):
    a, b = user.wallet("A", 100), user.wallet("B")
    rows = user.transfer(a, b, 40).json()
    assert {r["wallet_id"]: r["transfer_direction"] for r in rows} == {a: "out", b: "in"}
    response = user.request("PATCH", f"/api/transaction/{rows[0]['id']}", json={"note": "x"})
    assert response.status_code == 400


def test_long_notes_are_rejected(user):
    wallet = user.wallet("Cash", 1)
    path = f"/api/transaction/{transactions(user)[0]['id']}"
    assert user.request("PATCH", path, json={"note": "n" * 51}).status_code == 422
    assert user.request("PATCH", path, json={"amount": None}).status_code == 422
    assert user.balance(wallet) == 1


def test_list_is_newest_first_even_after_an_edit(user):
    wallet = user.wallet("Cash")
    ids = [user.income(wallet, n).json()["id"] for n in (1, 2, 3)]
    user.request("PATCH", f"/api/transaction/{ids[0]}", json={"note": "edited"})
    assert [t["id"] for t in transactions(user)] == ids[::-1]
