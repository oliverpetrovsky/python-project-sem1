GAME MANAGEMENT API
===================

A digital video game store and library built with FastAPI and Pydantic.
Players can top up a wallet, buy games and review them. Publishers can publish,
update and delete their own games and see their sales. All data is saved in
JSON files, so it survives a server restart.


HOW TO INSTALL AND RUN
----------------------
1. Install the packages:
       pip install -r requirements.txt

2. Start the server:
       uvicorn --reload main:app

3. Open http://127.0.0.1:8000/docs in a browser to try every endpoint.

4. Run the tests from a clean start:
       - stop the server
       - delete the data/ folder next to main.py
       - start the server again:  uvicorn --reload main:app
       - in a second terminal:    python3 check_yourproject.py
   It should end with "Failed: 0".

On a clean start the JSON files are recreated with the starter data, and the user starts as guest.


ROLES
-----
Guest (not logged in)
    Can browse and filter games, read reviews and see store stats.

Player
    Everything a guest can do, plus top up a wallet, buy games, and review
    games they own (one review per game).

Publisher
    Everything a guest can do, plus publish games, update and delete their
    own games, and see the sales of their games.

Only one user is logged in at a time. The server keeps the logged-in user in
CURRENT_USER and their role in toggle (0 = guest, 1 = player, 2 = publisher).
/login and /create set them, and /logout resets them. The server starts with the user as guest (toggle = 0).


DATA FILES (data/ folder)
-------------------------
players.json     id, uname, pwd, balance, games (owned game ids)
publishers.json  id, uname, pwd, games (published game ids), balance (null)
games.json       id, title, publisher, price, copies, beingSold, description, year
reviews.json     id, game, player, description, rating
purchases.json   id, player, game, price, purchased_on

Starter data: acc is guest, publisher eve_games
(password "special_password") and the game lotm (Lord of the Mysteries).


TEAM
----
Shreyas   Home: GET /, GET /health, POST /create, POST /login, POST /logout
Tanush    Games: GET /games, GET /games/{game_id}
Abhinav   Games: POST /games, PATCH /games/{game_id}, DELETE /games/{game_id}
Rishabh   Reviews: POST /games/{game_id}/review, GET /games/{game_id}/reviews
Tanmay    User profile: GET /me, PATCH /me, GET /stats
Harsh     Transactions: POST /me/topup, POST /purchase, GET /purchases


=====================================================================
ENDPOINTS
=====================================================================

---------------------------------------------------------------------
HOME (Shreyas)
---------------------------------------------------------------------

GET /
Desc: Greets the user based on their login status.
- Checks if the user is logged in or not
- If not logged in, it says "guest", otherwise it shows the username
Input format: N/A
Output format: String
Status codes:
    200 - Operation successful.

GET /health
Desc: Returns the server health of the FastAPI application.
- Returns ok if the server is running
Input format: N/A
Output format: dictionary (status)
Status codes:
    200 - Operation successful.

POST /create?mode=1
Desc: Lets the user create their account and sign in. mode = 1 makes a
player (default), mode = 2 makes a publisher.
- Checks if the username already exists
- Checks that the password contains both letters and numbers, and only those
- Both fields have a min/max length (uname 1 to 50, pwd 8 to 20)
- Generates a unique account id automatically (play2, pub2, ...)
- Logs the user in automatically after sign-up and saves them to the data files
- A new player starts with zero balance and no games
- A new publisher starts with no games and publishes them separately
Input format: UserSignUp (uname, pwd)
Output format: dictionary (status, id, uname)
Status codes:
    201 - Account created.
    409 - Username already taken.
    422 - Invalid mode, password or username format.

POST /login
Desc: Lets the user log in to an existing account.
- Checks if the username exists
- Checks that the username and password match an existing account
- Sets the login status from toggle = 0 (guest) to 1 (player) or 2 (publisher)
Input format: UserLogin (uname, pwd)
Output format: dictionary (status, message)
Status codes:
    200 - Operation successful.
    404 - Username not found.
    422 - Username and password don't match.

POST /logout
Desc: Ends the current session and logs the user out.
- Sets the login status to toggle = 0 (guest)
Input format: N/A
Output format: dictionary (status)
Status codes:
    200 - Operation successful.

Helpers:
get_next_id()       - finds the highest id number in a list and returns the next
                      one, e.g. play2 or pub2
create_player()     - makes a new player account and saves it to players.json
create_publisher()  - makes a new publisher account and saves it to publishers.json
is_substring()      - used by the title search in GET /games


---------------------------------------------------------------------
GAMES: BROWSING (Tanush)
---------------------------------------------------------------------

GET /games
Desc: Lists all games, with optional filters. Open to everyone.
Output: list[GameOut]
    (id, title, publisher, price, copies, beingSold, description, year, rating)
Query parameters (all optional, can be combined):
    publisher  - publisher name contains this text (not case-sensitive)
    search     - title contains this text (not case-sensitive)
    beingSold  - true or false
    price      - number filter
    copies     - number filter
    year       - number filter
    rating     - number filter (decimals allowed)
Number filters take >=, <=, >, <, ==, = or a plain number (exact match).
They are read by parse_range(). A value that isn't a number returns 422.
Each game is shown through game_view(), which works out rating as the average
of its reviews, rounded to 2 decimals (0.0 if it has none).
Status codes:
    200 - Operation successful.
    422 - Invalid filter value.

GET /games/{game_id}
Desc: Shows the details of one game. Open to everyone.
Path parameter: game_id
Output: GameOut
find_game() looks up the game, and the result is shown through game_view().
Status codes:
    200 - Operation successful.
    404 - Game not found.


---------------------------------------------------------------------
GAMES: PUBLISHING (Abhinav)
---------------------------------------------------------------------

POST /games
Desc: Lets a publisher publish a new game. Checks that the user is logged in
and is a publisher, and that no game already has this id. Adds the game to
GAMES and to the publisher's list of games.
Input: GameCreate
    (id, title, price, copies, beingSold, description, year)
    price, copies and year must be 0 or more, id and title can't be empty.
Output: GameOut
Status codes:
    201 - Game published.
    401 - Not logged in.
    403 - Logged in as a player, not a publisher.
    409 - A game with this id already exists.
    422 - Invalid body (e.g. negative price, empty title).

PATCH /games/{game_id}
Desc: Lets a publisher update their own game. Any of the fields can be
changed, except the game id.
Path parameter: game_id
Input: GameUpdate
    (title, price, copies, beingSold, description, year, all optional)
Output: GameOut
Status codes:
    200 - Game updated.
    401 - Not logged in.
    403 - Logged in as a player, or the game belongs to another publisher.
    404 - Game not found.
    422 - Invalid body.

DELETE /games/{game_id}
Desc: Lets a publisher delete their own game. The game is removed from GAMES,
from the publisher's list, and from every player's library, and its reviews
are deleted. Purchase history is kept.
Path parameter: game_id
Output: no response body.
Status codes:
    204 - Game deleted.
    401 - Not logged in.
    403 - Logged in as a player, or the game belongs to another publisher.
    404 - Game not found.


---------------------------------------------------------------------
REVIEWS (Rishabh)
---------------------------------------------------------------------

POST /games/{game_id}/review
Desc: Lets a player who owns the game submit a review. Each player can review
a game only once.
Path parameter: game_id
Input: ReviewIn (description: 1 to 500 characters, rating: 0 to 5)
Output: ReviewOut (id, game, player, description, rating)
find_game() makes sure the game exists. next_review_id() goes through all
existing reviews, finds the largest review number and returns the next one
as rev{highest + 1}.
Status codes:
    201 - Review submitted.
    401 - Not logged in.
    403 - Not a player.
    404 - Game not found.
    409 - Player doesn't own the game, or has already reviewed it.
    422 - Invalid body.

GET /games/{game_id}/reviews
Desc: Shows all reviews of a game. Open to everyone.
Path parameter: game_id
Output: list[ReviewOut]
find_game() makes sure the game exists, then it returns every review in
REVIEWS that belongs to this game.
Status codes:
    200 - Operation successful.
    404 - Game not found.


---------------------------------------------------------------------
USER PROFILE (Tanmay)
---------------------------------------------------------------------

GET /me
Desc: Lets the user view their details, with the password hidden.
Input: N/A
Output: UserOut (id, uname, games, balance)
Status codes:
    200 - Operation successful.
    401 - User not logged in.

PATCH /me
Desc: Lets the user update their username and/or password.
- Checks that the new username isn't already taken
- Checks that the password has both letters and numbers
- Both fields must be 8 to 30 characters
- If the user is a publisher, the "publisher" field of all their games is
  updated to the new username too
Input: UserPatch (uname, pwd, both optional)
Output: String ("Update Successful")
Status codes:
    200 - Operation successful.
    401 - User not logged in.
    422 - Username taken, or invalid username or password.


---------------------------------------------------------------------
TRANSACTIONS (Harsh)
---------------------------------------------------------------------

POST /me/topup
Desc: Lets a player add money to their wallet. Amount has to be between 1
and 10,000.
Input: TopupIn (amount)
Output: TopupOut (uname, balance)
Status codes:
    200 - Operation successful.
    401 - Not logged in.
    403 - Not a player.
    422 - Invalid amount.

POST /purchase?game_id=
Desc: Lets a player buy a game. Before buying, it checks that the game is on
sale, the player doesn't already own it, there are copies left and the
balance is enough. Then it cuts the price from the balance, adds the game to
the player's games, reduces copies by 1 and saves a purchase record.
Query parameter: game_id
Output: PurchaseOut (id, player, game, price, purchased_on)
Status codes:
    201 - Game bought.
    401 - Not logged in.
    403 - Not a player.
    404 - Game not found.
    409 - Not on sale, already owned, no copies left, or not enough balance.

GET /purchases
Desc: Players see what they bought, publishers see the sales of their games.
Output: list[PurchaseOut]
Status codes:
    200 - Operation successful.
    401 - Not logged in.

Helpers:
current_player()   - makes sure a player is logged in and returns them
next_purchase_id() - finds the highest purchase id and returns pur{highest + 1}
find_game()        - finds the game in GAMES, 404 if it doesn't exist


---------------------------------------------------------------------
REPORT
---------------------------------------------------------------------

GET /stats
Desc: Store report. Open to everyone. Shows the number of games, games on
sale, players, publishers, reviews and purchases, plus total revenue, the
best-selling game and the top-rated game.
Status codes:
    200 - Operation successful.


=====================================================================
TEST CHECKLIST (check_yourproject.py)
=====================================================================
The test script runs 157 checks in 12 parts, from a clean start:

[ ]  1. Starter data: home greets adam, health, /me, the lotm game and its
        review, no purchases, stats on a clean start
[ ]  2. Logged out: every protected endpoint gives 401
[ ]  3. Sign up: new player and publisher, auto login, balance and games
        ignored, taken username (409), bad mode / username / password (422)
[ ]  4. Login: unknown username (404), wrong or missing password (422)
[ ]  5. Publish games: new games, duplicate id (409), bad fields (422)
[ ]  6. Filters and search: publisher, price, copies, year, rating,
        beingSold, search, combined filters, bad values (422)
[ ]  7. Update games, and what a publisher may not do (403)
[ ]  8. Purchases refused: no money, not on sale, sold out, unknown game
[ ]  9. Top up, buy and review: limits, balances, copies, one review each,
        average rating
[ ] 10. Player profile: bad usernames and passwords (422), password change
[ ] 11. Publisher sales, stats with revenue 1400, rename keeps games
[ ] 12. Delete a game: reviews gone, sales history kept, old id reusable

Last run: Passed: 157   Failed: 0
