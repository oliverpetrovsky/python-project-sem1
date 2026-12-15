"""Test script for main.py (Game Management API, a small Steam).

Before EVERY run (checks need a clean start):
    1. Stop the server.
    2. Delete the "data" folder next to main.py.
    3. Start it again:  uvicorn main:app
Then, in a second terminal:  python check_steam.py

This API has no role headers. The server remembers ONE logged-in user, so the
script changes roles with /login and /logout. On a clean start nobody is
logged in (guest), so the script logs in as the player "adam" first.

Expected data, worked out by hand:
    step                      hades copies   ravi    meera   adam   sales
    games published                2           0       0     500      0
    ravi tops up 1000              2        1000       0     500      0
    ravi buys hades (250)          1         750       0     500    250
    ravi +150, buys elden (900)    1           0       0     500   1150
    meera +500, buys hades (250)   0           0     250     500   1400
"""
import sys
import requests

BASE = "http://127.0.0.1:8000"  # where your server is running
passed = 0
failed = 0


def check(name, response, expected_status, test=None):
    """PASS if the status code is the expected one and, when a test is given,
    the test says True for the reply body (the reply, turned into Python data)."""
    global passed, failed
    ok = response.status_code == expected_status
    if ok and test is not None:
        try:
            ok = test(response.json())
        except Exception:  # the reply had a different shape than expected
            ok = False
    if ok:
        passed = passed + 1
        print("PASS " + name)
    else:
        failed = failed + 1
        print("FAIL " + name + " (got " + str(response.status_code) +
              ", expected " + str(expected_status) + ") " + response.text[:100])


def get(path, **kwargs):
    return requests.get(BASE + path, timeout=10, **kwargs)


def post(path, **kwargs):
    return requests.post(BASE + path, timeout=10, **kwargs)


def patch(path, **kwargs):
    return requests.patch(BASE + path, timeout=10, **kwargs)


def delete(path):
    return requests.delete(BASE + path, timeout=10)


def login(uname, pwd):
    check("login as " + uname, post("/login", json={"uname": uname, "pwd": pwd}), 200,
          lambda d: d["status"] == "login credentials updated." and d["message"].endswith(uname))


def signup(mode, **user):
    return post("/create", params={"mode": mode}, json=user)


def ids(games):
    return sorted(g["id"] for g in games)


HADES = {"id": "hades", "title": "Hades", "price": 300, "copies": 2, "beingSold": True,
         "description": "Escape the underworld", "year": 2021}
CELESTE = {"id": "celeste", "title": "Celeste", "price": 150, "copies": 0, "year": 2018}
ELDEN = {"id": "elden", "title": "Elden Ring", "price": 900, "copies": 5, "year": 2022}
REVIEW = {"description": "Great game", "rating": 4}


print("\n--- 1. Reading the starter data ---")
check("clean start: not logged in", get("/me"), 401)
login("adam", "password")
check("home greets adam", get("/"), 200, lambda d: "adam" in d)
check("health", get("/health"), 200, lambda d: d == {"status": "ok"})
check("me: adam, password hidden", get("/me"), 200,
      lambda d: d == {"id": "play1", "uname": "adam", "games": ["lotm"], "balance": 500})
check("list games: 1 starter game", get("/games"), 200,
      lambda d: len(d) == 1 and d[0]["id"] == "lotm" and d[0]["rating"] == 5.0)
check("get one game", get("/games/lotm"), 200,
      lambda d: d["title"] == "Lord of the Mysteries" and d["year"] == 2020
      and d["publisher"] == "eve_games")
check("get a game that does not exist", get("/games/nope"), 404)
check("reviews of lotm: 1", get("/games/lotm/reviews"), 200,
      lambda d: len(d) == 1 and d[0]["id"] == "rev1")
check("reviews of a game that does not exist", get("/games/nope/reviews"), 404)
check("adam has no purchases", get("/purchases"), 200, lambda d: d == [])
check("stats on a clean start", get("/stats"), 200,
      lambda d: d == {"games": 1, "games_on_sale": 0, "players": 1, "publishers": 1,
                      "reviews": 1, "purchases": 0, "total_revenue": 0,
                      "best_selling_game_id": None, "top_rated_game_id": "lotm"})

print("\n--- 2. Logged out: every protected endpoint says 401 ---")
check("logout", post("/logout"), 200, lambda d: d == {"status": "Logged out"})
check("home greets guest", get("/"), 200, lambda d: "guest" in d)
check("guest: see profile", get("/me"), 401)
check("guest: change password", patch("/me", json={"pwd": "guest1234"}), 401)
check("guest: publish a game", post("/games", json=HADES), 401)
check("guest: update a game", patch("/games/lotm", json={"price": 1}), 401)
check("guest: delete a game", delete("/games/lotm"), 401)
check("guest: review a game", post("/games/lotm/review", json=REVIEW), 401)
check("guest: top up", post("/me/topup", json={"amount": 10}), 401)
check("guest: buy a game", post("/purchase", params={"game_id": "lotm"}), 401)
check("guest: see purchases", get("/purchases"), 401)

print("\n--- 3. Sign up ---")
check("sign up player ravi", signup(1, uname="gamer_ravi", pwd="ravi12345",
                                   balance=9999, games=["lotm"]), 201,
      lambda d: d["id"] == "play2" and d["uname"] == "gamer_ravi")
check("a new sign-up is logged in", get("/me"), 200, lambda d: d["uname"] == "gamer_ravi")
check("sign-up ignores balance and games", get("/me"), 200,
      lambda d: d["balance"] == 0 and d["games"] == [])
post("/logout")  # so the next sign-ups start from the same state
check("sign up publisher nova", signup(2, uname="studio_nova", pwd="nova12345", games=["lotm"]), 201,
      lambda d: d["id"] == "pub2" and d["uname"] == "studio_nova")
post("/logout")
check("sign up player meera", signup(1, uname="gamer_meera", pwd="meera1234"), 201,
      lambda d: d["id"] == "play3")
post("/logout")
check("sign up: username taken", signup(1, uname="gamer_ravi", pwd="other1234"), 409)
check("sign up: username taken by the other role", signup(2, uname="adam", pwd="other1234"), 409)
check("sign up: invalid mode", signup(3, uname="mode_three", pwd="mode12345"), 422)
check("sign up: empty username", signup(1, uname="", pwd="abcd1234"), 422)
check("sign up: password too short", signup(1, uname="bad_one", pwd="ab12"), 422)
check("sign up: password too long", signup(1, uname="bad_one", pwd="a1" * 16), 422)
check("sign up: password only letters", signup(1, uname="bad_one", pwd="abcdefgh"), 422)
check("sign up: password only digits", signup(1, uname="bad_one", pwd="12345678"), 422)
check("sign up: password missing", signup(1, uname="bad_one"), 422)

print("\n--- 4. Login ---")
check("login: unknown username", post("/login", json={"uname": "ghost", "pwd": "ghost1234"}), 404)
check("login: wrong password", post("/login", json={"uname": "adam", "pwd": "wrong123"}), 422)
check("login: password missing", post("/login", json={"uname": "adam"}), 422)
login("studio_nova", "nova12345")
check("me: new publisher has no games", get("/me"), 200,
      lambda d: d == {"id": "pub2", "uname": "studio_nova", "games": [], "balance": None})

print("\n--- 5. Publisher: publish games ---")
check("publish hades", post("/games", json=HADES), 201,
      lambda d: d["id"] == "hades" and d["publisher"] == "studio_nova"
      and d["price"] == 300 and d["copies"] == 2 and d["rating"] == 0.0)
check("publish celeste (0 copies)", post("/games", json=CELESTE), 201,
      lambda d: d["copies"] == 0)
check("publish elden: on sale by default", post("/games", json=ELDEN), 201,
      lambda d: d["beingSold"] is True and d["description"] == "")
check("publish the same id again", post("/games", json=HADES), 409)
check("publish: negative price", post("/games", json=dict(HADES, id="x1", price=-1)), 422)
check("publish: negative copies", post("/games", json=dict(HADES, id="x2", copies=-1)), 422)
check("publish: empty id", post("/games", json=dict(HADES, id="")), 422)
check("publish: empty title", post("/games", json=dict(HADES, id="x3", title="")), 422)
check("publish: fields missing", post("/games", json={"id": "x4"}), 422)
check("refused games were not added", get("/games"), 200,
      lambda d: ids(d) == ["celeste", "elden", "hades", "lotm"])
check("publisher now owns 3 games", get("/me"), 200,
      lambda d: d["games"] == ["hades", "celeste", "elden"])

print("\n--- 6. Filters and search ---")
for label, params, expected in [
    ("publisher=NOVA", {"publisher": "NOVA"}, ["celeste", "elden", "hades"]),
    ("price >=300", {"price": ">=300"}, ["elden", "hades"]),
    ("price <=150", {"price": "<=150"}, ["celeste", "lotm"]),
    ("price >150", {"price": ">150"}, ["elden", "hades"]),
    ("price <300", {"price": "<300"}, ["celeste", "lotm"]),
    ("price ==150", {"price": "==150"}, ["celeste"]),
    ("price =150", {"price": "=150"}, ["celeste"]),
    ("price 300", {"price": "300"}, ["hades"]),
    ("copies 0", {"copies": "0"}, ["celeste"]),
    ("copies >=5", {"copies": ">=5"}, ["elden", "lotm"]),
    ("year >2020", {"year": ">2020"}, ["elden", "hades"]),
    ("rating >=4.5", {"rating": ">=4.5"}, ["lotm"]),
    ("rating <1", {"rating": "<1"}, ["celeste", "elden", "hades"]),
    ("beingSold=false", {"beingSold": "false"}, ["lotm"]),
    ("search ignores case and extra spaces", {"search": "ELDEN   ring"}, ["elden"]),
    ("two filters together", {"price": ">100", "year": "<2021"}, ["celeste"]),
    ("search with no match", {"search": "zzz"}, []),
]:
    check("filter " + label, get("/games", params=params), 200,
          lambda d: ids(d) == expected)
check("filter: beingSold is not true/false", get("/games", params={"beingSold": "maybe"}), 422)
check("filter: price is not a number", get("/games", params={"price": "cheap"}), 422)

print("\n--- 7. Publisher: update, and what a publisher may not do ---")
check("update hades price to 250", patch("/games/hades", json={"price": 250}), 200,
      lambda d: d["price"] == 250 and d["title"] == "Hades" and d["copies"] == 2)
check("the new price was saved", get("/games/hades"), 200, lambda d: d["price"] == 250)
check("update title, text, year, on-sale flag",
      patch("/games/celeste", json={"title": "Celeste Deluxe", "description": "Climb",
                                    "year": 2019, "beingSold": False}), 200,
      lambda d: d["title"] == "Celeste Deluxe" and d["description"] == "Climb"
      and d["year"] == 2019 and d["beingSold"] is False and d["price"] == 150)
check("put celeste back on sale", patch("/games/celeste", json={"beingSold": True}), 200,
      lambda d: d["beingSold"] is True)
check("update a game that does not exist", patch("/games/nope", json={"price": 1}), 404)
check("update another publisher's game", patch("/games/lotm", json={"price": 99}), 403)
check("lotm did not change", get("/games/lotm"), 200, lambda d: d["price"] == 0)
check("update: price is not a number", patch("/games/hades", json={"price": "free"}), 422)
check("update: negative price", patch("/games/hades", json={"price": -50}), 422)
check("set hades price back to 250", patch("/games/hades", json={"price": 250}), 200)
check("update: negative copies", patch("/games/hades", json={"copies": -5}), 422)
check("set hades copies back to 2", patch("/games/hades", json={"copies": 2}), 200)
check("delete another publisher's game", delete("/games/lotm"), 403)
check("delete a game that does not exist", delete("/games/nope"), 404)
check("publisher cannot review", post("/games/hades/review", json=REVIEW), 403)
check("publisher cannot top up", post("/me/topup", json={"amount": 10}), 403)
check("publisher cannot buy", post("/purchase", params={"game_id": "hades"}), 403)
check("no sales yet", get("/purchases"), 200, lambda d: d == [])

print("\n--- 8. Player: rules that refuse a purchase ---")
login("gamer_ravi", "ravi12345")
check("player cannot publish", post("/games", json=dict(HADES, id="x5")), 403)
check("player cannot update a game", patch("/games/hades", json={"price": 1}), 403)
check("player cannot delete a game", delete("/games/hades"), 403)
check("buy with no money", post("/purchase", params={"game_id": "hades"}), 409)
check("buy a game that does not exist", post("/purchase", params={"game_id": "nope"}), 404)
check("buy without a game_id", post("/purchase"), 422)
check("buy a game that is not on sale", post("/purchase", params={"game_id": "lotm"}), 409)
check("buy a sold-out game", post("/purchase", params={"game_id": "celeste"}), 409)
check("refused purchases: ravi unchanged", get("/me"), 200,
      lambda d: d["balance"] == 0 and d["games"] == [])
check("refused purchases: hades still 2 copies", get("/games/hades"), 200,
      lambda d: d["copies"] == 2)

print("\n--- 9. Top up, buy, review ---")
check("top up 0", post("/me/topup", json={"amount": 0}), 422)
check("top up negative", post("/me/topup", json={"amount": -5}), 422)
check("top up above 10000", post("/me/topup", json={"amount": 10001}), 422)
check("top up 1000", post("/me/topup", json={"amount": 1000}), 200,
      lambda d: d == {"uname": "gamer_ravi", "balance": 1000})
check("ravi buys hades for 250", post("/purchase", params={"game_id": "hades"}), 201,
      lambda d: d["id"] == "pur1" and d["player"] == "play2" and d["price"] == 250)
check("ravi: balance 750, owns hades", get("/me"), 200,
      lambda d: d["balance"] == 750 and d["games"] == ["hades"])
check("hades copies 2 -> 1", get("/games/hades"), 200, lambda d: d["copies"] == 1)
check("buy a game you already own", post("/purchase", params={"game_id": "hades"}), 409)
check("elden costs 900, ravi has 750", post("/purchase", params={"game_id": "elden"}), 409)
check("top up 150", post("/me/topup", json={"amount": 150}), 200, lambda d: d["balance"] == 900)
check("buy elden with exactly enough money", post("/purchase", params={"game_id": "elden"}), 201,
      lambda d: d["id"] == "pur2" and d["price"] == 900)
check("ravi: balance 0, owns 2 games", get("/me"), 200,
      lambda d: d["balance"] == 0 and d["games"] == ["hades", "elden"])
check("ravi has 2 purchases", get("/purchases"), 200,
      lambda d: [p["game"] for p in d] == ["hades", "elden"])
check("review a game you do not own", post("/games/celeste/review", json=REVIEW), 409)
check("review a game that does not exist", post("/games/nope/review", json=REVIEW), 404)
check("review: rating above 5", post("/games/hades/review", json=dict(REVIEW, rating=6)), 422)
check("review: rating below 0", post("/games/hades/review", json=dict(REVIEW, rating=-1)), 422)
check("review: empty text", post("/games/hades/review", json=dict(REVIEW, description="")), 422)
check("review: text over 500 characters",
      post("/games/hades/review", json=dict(REVIEW, description="a" * 501)), 422)
check("ravi rates hades 4", post("/games/hades/review", json=REVIEW), 201,
      lambda d: d["id"] == "rev2" and d["player"] == "play2" and d["rating"] == 4.0)
check("review the same game twice", post("/games/hades/review", json=REVIEW), 409)

login("gamer_meera", "meera1234")
check("meera tops up 500", post("/me/topup", json={"amount": 500}), 200,
      lambda d: d["balance"] == 500)
check("meera buys the last hades", post("/purchase", params={"game_id": "hades"}), 201,
      lambda d: d["id"] == "pur3" and d["player"] == "play3")
check("meera rates hades 3", post("/games/hades/review", json=dict(REVIEW, rating=3)), 201,
      lambda d: d["id"] == "rev3")
check("hades: 0 copies, average rating 3.5", get("/games/hades"), 200,
      lambda d: d["copies"] == 0 and d["rating"] == 3.5)
check("hades has 2 reviews", get("/games/hades/reviews"), 200, lambda d: len(d) == 2)

print("\n--- 10. Player profile ---")
login("adam", "password")
check("buy hades after it sold out", post("/purchase", params={"game_id": "hades"}), 409)
check("adam still has 500", get("/me"), 200, lambda d: d["balance"] == 500)
check("adam already reviewed lotm", post("/games/lotm/review", json=REVIEW), 409)
check("new username is empty string", patch("/me", json={"uname": ""}), 422)
check("new username already taken", patch("/me", json={"uname": "gamer_ravi"}), 422)
check("new password too short", patch("/me", json={"pwd": "ab1"}), 422)
check("new password without digits", patch("/me", json={"pwd": "abcdefgh"}), 422)
check("empty update changes nothing", patch("/me", json={"uname": None, "pwd": None}), 200)
check("change password", patch("/me", json={"pwd": "newpass123"}), 200,
      lambda d: d == "Update Successful")
post("/logout")
check("old password no longer works",
      post("/login", json={"uname": "adam", "pwd": "password"}), 422)
login("adam", "newpass123")

print("\n--- 11. Publisher: sales, report, rename ---")
login("studio_nova", "nova12345")
check("publisher sees 3 sales", get("/purchases"), 200,
      lambda d: [p["id"] for p in d] == ["pur1", "pur2", "pur3"])
check("stats after 3 sales: revenue 1400", get("/stats"), 200,
      lambda d: d == {"games": 4, "games_on_sale": 3, "players": 3, "publishers": 2,
                      "reviews": 3, "purchases": 3, "total_revenue": 1400,
                      "best_selling_game_id": "hades", "top_rated_game_id": "lotm"})
check("publisher renames itself", patch("/me", json={"uname": "nova_games"}), 200)
check("after rename: games show the new name", get("/games/hades"), 200,
      lambda d: d["publisher"] == "nova_games")
check("after rename: still sees 3 sales", get("/purchases"), 200, lambda d: len(d) == 3)
check("rename back", patch("/me", json={"uname": "studio_nova"}), 200)

print("\n--- 12. Delete a game ---")
check("delete own game", delete("/games/hades"), 204)
check("deleted game is gone", get("/games/hades"), 404)
check("its reviews are gone", get("/games/hades/reviews"), 404)
check("delete it again", delete("/games/hades"), 404)
check("publisher's list no longer has it", get("/me"), 200,
      lambda d: d["games"] == ["celeste", "elden"])
check("stats after delete: sales history is kept", get("/stats"), 200,
      lambda d: d["games"] == 3 and d["games_on_sale"] == 2 and d["reviews"] == 1
      and d["purchases"] == 3 and d["total_revenue"] == 1400)
check("publish a NEW game with the old id", post("/games", json=dict(HADES, price=100)), 201)
login("gamer_ravi", "ravi12345")
check("ravi tops up 100", post("/me/topup", json={"amount": 100}), 200)
check("old buyer does not already own the new game",
      post("/purchase", params={"game_id": "hades"}), 201, lambda d: d["price"] == 100)

print("\nPassed: " + str(passed) + "   Failed: " + str(failed))
sys.exit(1 if failed > 0 else 0)
