import pytest


def test_clearing_the_description_keeps_wallets_readable(user):
    wallet = user.wallet("Cash")
    for blank in ("", None, "   "):
        response = user.request("PATCH", f"/api/wallet/{wallet}", json={"description": blank})
        assert response.status_code == 200
        assert response.json()["description"] is None
    assert user.request("GET", "/api/wallet/").status_code == 200
    assert user.request("GET", "/api/dashboard/").status_code == 200


def test_wallet_with_legacy_blank_description_is_readable(user, run_sql):
    wallet = user.wallet("Old")
    run_sql("UPDATE wallets SET description = '' WHERE id = :id", id=wallet)
    assert user.request("GET", "/api/wallet/").status_code == 200


@pytest.mark.parametrize("name", [None, "", "   ", "x" * 51, "nul\x00"])
def test_invalid_names_are_rejected(user, name):
    wallet, category = user.wallet("Cash"), user.category()
    assert user.request("PATCH", f"/api/wallet/{wallet}", json={"name": name}).status_code == 422
    assert user.request("PATCH", f"/api/category/{category}", json={"name": name}).status_code == 422
    assert user.request("POST", "/api/wallet/", json={"name": name}).status_code == 422


def test_wallet_cannot_be_renamed_to_an_existing_name(user):
    user.wallet("Cash")
    other = user.wallet("Bank")
    assert user.request("PATCH", f"/api/wallet/{other}", json={"name": "cash"}).status_code == 400
    assert user.request("PATCH", f"/api/wallet/{other}", json={"name": "BANK"}).status_code == 200


def test_wallet_with_transactions_cannot_be_deleted_until_empty(user):
    wallet = user.wallet("Cash", 10)
    response = user.request("DELETE", f"/api/wallet/{wallet}")
    assert response.status_code == 409
    assert "transactions" in response.json()["detail"]

    transaction = user.request("GET", "/api/transaction/").json()[0]["id"]
    assert user.request("DELETE", f"/api/transaction/{transaction}").status_code == 204
    assert user.request("DELETE", f"/api/wallet/{wallet}").status_code == 204


def test_ids_beyond_the_database_range(user):
    assert user.request("GET", "/api/wallet/99999999999").status_code == 422
