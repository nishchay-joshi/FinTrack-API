from concurrent.futures import ThreadPoolExecutor


def login(client, email, password="password1"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_email_ignores_case(client, user):
    assert login(client, user.email.upper()).status_code == 200
    response = client.post(
        "/api/auth/register",
        json={"username": "someone-else", "email": user.email.upper(), "password": "password1"},
    )
    assert response.status_code == 400


def test_short_wrong_password_is_unauthorised(client, user):
    assert login(client, user.email, "x").status_code == 401


def test_repeated_failures_are_limited(client, user):
    codes = [login(client, user.email, "wrong-password").status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]
    assert int(login(client, user.email).headers["Retry-After"]) > 0


def test_successful_login_resets_the_limit(client, user):
    for _ in range(2):
        for _ in range(9):
            login(client, user.email, "wrong-password")
        assert login(client, user.email).status_code == 200


def test_simultaneous_registration(client):
    payload = {"username": "racer", "email": "racer@example.com", "password": "password1"}
    with ThreadPoolExecutor(4) as pool:
        responses = pool.map(
            lambda _: client.post("/api/auth/register", json=payload), range(4)
        )
        assert sorted(r.status_code for r in responses) == [201, 400, 400, 400]


def test_users_cannot_reach_each_others_data(new_user):
    alice, bob = new_user(), new_user()
    wallet = alice.wallet("Alice", 50)
    transaction = alice.request("GET", "/api/transaction/").json()[0]["id"]
    own = bob.wallet("Bob", 50)

    assert bob.request("GET", f"/api/wallet/{wallet}").status_code == 404
    assert bob.request("DELETE", f"/api/transaction/{transaction}").status_code == 404
    assert bob.income(wallet, 1).status_code == 404
    assert bob.transfer(own, wallet, 1).status_code == 404
    assert bob.expense(own, 1, alice.category()).status_code == 404
    assert alice.balance(wallet) == 50
    assert bob.balance(own) == 50
