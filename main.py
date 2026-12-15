import json
import os
from copy import deepcopy
from datetime import date

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field, field_validator


app = FastAPI(
    title="Game Management API",
    description="A complete digital video game store and library management API built with FastAPI and Pydantic.",
    version="1.0",
)


default_game = {
    "id": "lotm",
    "title": "Lord of the Mysteries",
    "publisher": "",
    "price": 0,
    "copies": 1_000_000,
    "beingSold": False,
    "description": "A story of mystery, ritual and hidden powers.",
    "year": 2020,
}
default_player = {
    "id": "play1",
    "uname": "adam",
    "pwd": "password",
    "balance": 500,
    "games": [default_game["id"]],
}
default_publisher = {
    "id": "pub1",
    "uname": "eve_games",
    "pwd": "special_password",
    "games": [default_game["id"]],
    "balance": None,
}
default_review = {
    "id": "rev1",
    "game": default_game["id"],
    "player": default_player["id"],
    "description": "A great story with a slow start.",
    "rating": 5.0,
}

PLAYERS = [default_player]
PUBLISHERS = [default_publisher]
GAMES = [default_game]
REVIEWS = [default_review]
default_game["publisher"] = default_publisher["uname"]


def save_data(path, data):
    dir_name = os.path.dirname(path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def load_data(path, starter):
    if not os.path.exists(path):
        starting_list = []
        for item in starter:
            starting_list.append(dict(item))
        save_data(path, starting_list)
        return starting_list

    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception:
        starting_list = []
        for item in starter:
            starting_list.append(dict(item))
        save_data(path, starting_list)
        return starting_list

#initally the user is a guest
toggle = 0 
CURRENT_USER = None
match toggle:
    case 1:
        CURRENT_USER = default_player
    case 2:
        CURRENT_USER = default_publisher


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

PLAYERS_FILE = os.path.join(DATA_DIR, "players.json")
PUBLISHERS_FILE = os.path.join(DATA_DIR, "publishers.json")
GAMES_FILE = os.path.join(DATA_DIR, "games.json")
REVIEWS_FILE = os.path.join(DATA_DIR, "reviews.json")
PURCHASES_FILE = os.path.join(DATA_DIR, "purchases.json")

PLAYERS = load_data(PLAYERS_FILE, PLAYERS)
PUBLISHERS = load_data(PUBLISHERS_FILE, PUBLISHERS)
GAMES = load_data(GAMES_FILE, GAMES)
REVIEWS = load_data(REVIEWS_FILE, REVIEWS)

PURCHASES = load_data(PURCHASES_FILE, [])


if CURRENT_USER is not None:
    for user in PLAYERS + PUBLISHERS:
        if user["id"] == CURRENT_USER["id"]:
            CURRENT_USER = user

# Find game helper written by: Harsh
def find_game(game_id):
    for game in GAMES:
        if game["id"] == game_id:
            return game
    raise HTTPException(status_code=404, detail="Game Not Found")

# Helpers  by Harsh
def current_player():
    if CURRENT_USER is None:
        raise HTTPException(status_code=401, detail="You are not logged in")
    if toggle != 1:
        raise HTTPException(status_code=403, detail="Only players can do this")
    for player in PLAYERS:
        if player["id"] == CURRENT_USER["id"]:
            return player
    raise HTTPException(status_code=404, detail="Player Not Found")


def next_purchase_id():
    highest = 0
    for p in PURCHASES:
        number = p["id"][3:]
        if number.isdigit():
            highest = max(highest, int(number))
    return "pur" + str(highest + 1)


# GameOut model by: Tanush
class GameOut(BaseModel):
    id: str
    title: str
    publisher: str
    price: int
    copies: int
    beingSold: bool
    description: str
    year: int
    rating: float

# Helper to retrieve game info by: Tanush
def game_view(game):
    ratings = [r["rating"] for r in REVIEWS if r.get("game") == game["id"]]
    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else float(game.get("rating", 0.0))
    return {
        "id": game["id"],
        "title": game["title"],
        "publisher": game.get("publisher", game.get("publisher_id", "")),
        "price": game["price"],
        "copies": game["copies"],
        "beingSold": game["beingSold"],
        "description": game["description"],
        "year": game.get("year", game.get("Year", 2020)),
        "rating": avg_rating,
    }
# Tanush's part
def parse_range(val, is_float=False):
    # Return unbounded range if input is empty or None
    if not val:
        return None, None
    try:
        # Normalize input to a stripped string
        val = str(val).strip()
        # Offset used to convert strict inequalities (> or <) into inclusive bounds
        step = 0.01 if is_float else 1
        # Choose numeric parser based on expected type
        to_num = float if is_float else int

        # Handle inclusive lower bound (>= x)
        if val.startswith(">="):
            return to_num(val[2:].strip()), None
        # Handle inclusive upper bound (<= x)
        elif val.startswith("<="):
            return None, to_num(val[2:].strip())
        # Handle strict lower bound (> x) by shifting up by one step
        elif val.startswith(">"):
            return to_num(val[1:].strip()) + step, None
        # Handle strict upper bound (< x) by shifting down by one step
        elif val.startswith("<"):
            return None, to_num(val[1:].strip()) - step
        # Handle exact equality (== x or = x) as a closed single-value range
        elif val.startswith("=="):
            v = to_num(val[2:].strip())
            return v, v
        elif val.startswith("="):
            v = to_num(val[1:].strip())
            return v, v
        # Default to exact match when no operator prefix is given
        else:
            v = to_num(val)
            return v, v
    except ValueError:
        # Surface invalid numeric values as an HTTP 422 Unprocessable Entity error
        raise HTTPException(status_code=422, detail=f"Invalid filter value: {val}")

@app.get("/games", response_model=list[GameOut], tags=["games"], summary="List games")
def list_games(
    publisher: str | None = None,
    price: str | None = None,
    copies: str | None = None,
    beingSold: bool | None = None,
    year: str | None = None,
    rating: str | None = None,
    search: str | None = None,
):
    min_rating, max_rating = parse_range(rating, is_float=True)
    min_price, max_price = parse_range(price)
    min_copies, max_copies = parse_range(copies)
    min_year, max_year = parse_range(year)

    result = []
    for game in GAMES:
        item = game_view(game)
        if publisher and publisher.lower() not in item["publisher"].lower():
            continue
        if min_rating is not None and item["rating"] < min_rating:
            continue
        if max_rating is not None and item["rating"] > max_rating:
            continue
        if min_price is not None and item["price"] < min_price:
            continue
        if max_price is not None and item["price"] > max_price:
            continue
        if min_copies is not None and item["copies"] < min_copies:
            continue
        if max_copies is not None and item["copies"] > max_copies:
            continue
        if min_year is not None and item["year"] < min_year:
            continue
        if max_year is not None and item["year"] > max_year:
            continue
        if beingSold is not None and item["beingSold"] != beingSold:
            continue
        if search is not None and not is_substring(item["title"].lower(), search.lower()):
            continue
        result.append(item)
    return result

@app.get("/games/{game_id}", response_model=GameOut, tags=["games"], summary="get a game")
def get_game(game_id: str):
    return game_view(find_game(game_id))

# Rishabh's part

class ReviewIn(BaseModel):
    description: str = Field(min_length=1, max_length=500)
    rating: float = Field(ge=0, le=5)

class ReviewOut(BaseModel):
    id: str
    game: str
    player: str
    description: str
    rating: float


#Creates a new review_id by going through all reviews, finding the largest review_id number and return the next one
def next_review_id():
    highest = 0
    for r in REVIEWS:
        rid = str(r.get("id", ""))
        num_part = "".join(ch for ch in rid if ch.isdigit())          #joins only the integer part of the review_id to an empty string
        if num_part:
            highest = max(highest, int(num_part))                     #if num_part is a non-empty string, then the highest is the maximum of the previous highest and num_part
    return f"rev{highest + 1}"                                        #returns the next number after highest


@app.post("/games/{game_id}/review", response_model=ReviewOut, status_code=201, tags=["reviews"], summary="Submit a review")
def submit_review(game_id: str, review: ReviewIn):

    if CURRENT_USER is None or toggle == 0:                                                                #if the user is not authorised
        raise HTTPException(status_code=401, detail="User not logged in")

    if toggle != 1:
        raise HTTPException(status_code=403, detail="Only players can submit reviews")                     #publishers cannot submit a review

    find_game(game_id)

    if game_id not in CURRENT_USER.get("games", []):                                                       #if the user doesn't own the game
        raise HTTPException(status_code=409, detail="You must own this game to review it")

    if any(r["game"] == game_id and r["player"] == CURRENT_USER["id"] for r in REVIEWS):                   #if the user has already reviewed the game
        raise HTTPException(status_code=409, detail="You have already reviewed this game")

    new_review = {
        "id": next_review_id(),
        "game": game_id,
        "player": CURRENT_USER["id"],
        "description": review.description,
        "rating": review.rating,
    }

    REVIEWS.append(new_review)
    save_data(REVIEWS_FILE, REVIEWS)
    return new_review


@app.get("/games/{game_id}/reviews", response_model=list[ReviewOut], tags=["reviews"], summary="ALL: Get game reviews")
def get_reviews(game_id: str):
    find_game(game_id)  
    return [r for r in REVIEWS if r["game"] == game_id]                                                  #returns those reviews which have the game_id in question

# Abhinav's part

#Model for validating data required to publish the game
class GameCreate(BaseModel):
    id:str = Field(min_length=1)
    title:str =Field(min_length=1)
    price:int = Field(ge=0)
    copies: int =Field(ge=0)
    beingSold: bool =True
    description: str =""
    year: int =Field(ge=0)

#end point for publishing the game
@app.post("/games",response_model=GameOut, status_code=201, tags=["games"], summary="Publish a game")
def post_game(body: GameCreate):

    #checking if the user is logged in and is a publisher
    if toggle==0:
        raise HTTPException(status_code=401,detail="You need to log in")
    if toggle!=2:
        raise HTTPException(status_code=403,detail="Only publishers can publish the game")

    #checking if the game already exists
    for game in GAMES:
        if(body.id == game["id"]):
            raise HTTPException(status_code=409,detail="This game already exist")

    #saving new game
    temp_dict={"id":body.id,
        "title":body.title,
        "publisher":CURRENT_USER["uname"],
        "price":body.price,
        "copies":body.copies,
        "beingSold":body.beingSold,
        "description":body.description,
        "year":body.year}
    GAMES.append(temp_dict)
    save_data(GAMES_FILE,GAMES)

    #saving the updated publisher data
    for pub in PUBLISHERS:
        if pub["id"]==CURRENT_USER["id"]:
            pub["games"].append(body.id)
    save_data(PUBLISHERS_FILE,PUBLISHERS)
    return game_view(temp_dict)


#model for validating data required to update the game
class GameUpdate(BaseModel):
    title: str | None = Field(None, min_length=1)
    price: int | None = Field(None, ge=0)
    copies: int | None = Field(None, ge=0)
    beingSold: bool | None = None
    description: str | None = None
    year: int | None = Field(None, ge=0)

#endpoint for updating the game
@app.patch("/games/{game_id}", response_model=GameOut, tags=["games"], summary="Update a game")
def update_game(game_id: str,body:GameUpdate):

    #checking if the user is logged in and is a publisher
    if toggle==0:
        raise HTTPException(status_code=401,detail="Not logged in")
    if toggle==1:
        raise HTTPException(status_code=403,detail="Only publishers can update a game")

    game = find_game(game_id)

    check_publisher=False
    #checking if the game belongs to the publisher
    for pub in PUBLISHERS:
        if game_id in pub["games"] and pub["id"]==CURRENT_USER["id"]:
            check_publisher=True

    if check_publisher:
        if body.title is not None:
            game["title"]=body.title
        if body.price is not None:
            game["price"]=body.price
        if body.copies is not None:
            game["copies"]=body.copies
        if body.description is not None:
            game["description"]=body.description
        if body.beingSold is not None:
            game["beingSold"]=body.beingSold
        if body.year is not None:
            game["year"]=body.year
            game.pop("Year", None)
        save_data(GAMES_FILE, GAMES)
        return game_view(game)
    else:
        raise HTTPException(status_code=403,detail="Not your game")

#endpoint for deleting the game
@app.delete("/games/{game_id}", status_code=204, tags=["games"], summary="Delete a game")
def delete_game(game_id: str):

    #checking if the user is logged in and is a publisher
    if toggle==0:
        raise HTTPException(status_code=401,detail="Not logged in")
    if toggle!=2:
        raise HTTPException(status_code=403,detail="Only publishers can delete a game")

    # CHANGED: find_game() replaces the search loop (still 404 if missing)
    target_game = find_game(game_id)
    #checking if the game belongs to the publisher
    if target_game["publisher"] != CURRENT_USER["uname"]:
        raise HTTPException(status_code=403, detail="Not your game")

    intermediate_review = [r for r in REVIEWS if r["game"] != game_id]
    REVIEWS[:] = intermediate_review
    save_data(REVIEWS_FILE, REVIEWS)

    GAMES.remove(target_game)
    save_data(GAMES_FILE, GAMES)

    #remove deleted game from players' libraries
    for player in PLAYERS:
        if game_id in player.get("games", []):
            player["games"].remove(game_id)
    save_data(PLAYERS_FILE, PLAYERS)

    for pub in PUBLISHERS:
        if pub["id"] == CURRENT_USER["id"] and game_id in pub.get("games", []):
            pub["games"].remove(game_id)
            save_data(PUBLISHERS_FILE, PUBLISHERS)

    return Response(status_code=204)

# Shreyas' code
def get_next_id(prefix, collection):#helper func to create the next unique id
    highest = 0
    for u in collection:#parse the collection for largest category id till date and sequentially create the next one
        num = "".join(c for c in u.get("id", "") if c.isdigit())
        if num:
            highest = max(highest, int(num))
    return f"{prefix}{highest + 1}"


class UserSignUp(BaseModel):#class of a user with required fields and validations at sign up
    uname: str = Field(min_length=1, max_length=50, examples=["Roronoa Thunder"])
    pwd: str = Field(min_length=8, max_length=30)

    @field_validator("uname") #validates the the username uniqueness
    @classmethod
    def check_uname(cls, uname):#parses all user database to check for duplicates
        if uname in [user["uname"] for user in PLAYERS + PUBLISHERS]:
            raise HTTPException(status_code=409, detail="Username is already taken. Please choose a new one.")
        return uname

    @field_validator("pwd")#validates if password entered follows rules specified
    @classmethod
    def check_pwd(cls, pwd):#rule: password should contain both and only letters and numbers
        if not (pwd.isalpha()) and not (pwd.isdigit()) and pwd.isalnum():
            return pwd
        else:
            raise HTTPException(status_code=422, detail="Password must contain both letters and numbers.")

class UserLogin(BaseModel): #class of user with fields required for login
    uname: str
    pwd: str


def create_player(user: UserSignUp): #helper func to create a user account and save in databases
    player = {
        "id": get_next_id("play", PLAYERS),
        "uname": user.uname,
        "pwd": user.pwd,
        "balance": 0, #all player acc start with 0 balance and games
        "games": [],
    }
    PLAYERS.append(player)
    save_data(PLAYERS_FILE, PLAYERS) #save player data in PLAYERS database
    return player


def create_publisher(user: UserSignUp):
    publisher = {
        "id": get_next_id("pub", PUBLISHERS),
        "uname": user.uname,
        "pwd": user.pwd,
        "games": [],  #all publishers must publish games after acc creation
        "balance": None,
    }
    PUBLISHERS.append(publisher)
    save_data(PUBLISHERS_FILE, PUBLISHERS) #save publisher data in PUBLISHERS database
    return publisher


def is_substring(full, search) -> bool:
    full = " ".join(full.split())
    search = " ".join(search.split())

    return search in full


@app.get("/", tags=["home"]) # '/' endpoint as a greeter based on login status of user
def greet():
    if toggle == 0: #user not logged in
        user = "guest"
    else:
        user = CURRENT_USER["uname"]
    return "You are " + user + "!"


@app.get("/health", status_code=200, tags=["home"], summary="checks server health.")
def health(): # get method endpoint for checking server health
    return {"status": "ok"}


@app.post("/create", status_code=201, tags=["home"], summary="signing up new users. mode = 1 for players and 2 for publishers. By default, players are created")
def create(user: UserSignUp, mode: int = 1):#post method to create new acc and sign in
    global CURRENT_USER, toggle #make current user globally available
    if mode == 1:
        new_player = create_player(user)
        CURRENT_USER = new_player
        toggle = 1 #log the new user in as a player
        return {"status": "user has been signed up.", "id": new_player["id"], "uname": new_player["uname"]}

    elif mode == 2:
        new_publisher = create_publisher(user)
        CURRENT_USER = new_publisher
        toggle = 2  #log the new user in as a publisher
        return {"status": "user has been signed up.", "id": new_publisher["id"], "uname": new_publisher["uname"]}

    else:
        raise HTTPException(status_code=422, detail = "invalid mode. use '1' for player and '2' for publisher.") #invalid mode error


@app.post("/login", status_code=200, tags=["home"], summary="login to a existing ID.")
def login(cred: UserLogin): #post method to login to a exisiting acc
    global toggle, CURRENT_USER
    if cred.uname not in [user["uname"] for user in PLAYERS + PUBLISHERS]:#checks all user database for invalid entry
        raise HTTPException(404, "Invalid credentials. Username not found.")
    elif (cred.uname, cred.pwd) not in [(user["uname"], user["pwd"]) for user in PLAYERS + PUBLISHERS]:
        raise HTTPException(422, "Invalid credentials. Username and password do not match.")
    elif cred.uname in [user["uname"] for user in PLAYERS]:
        toggle = 1 #set toggle for player if valid acc provided is player
        for user in PLAYERS:
            if cred.uname == user["uname"]:
                CURRENT_USER = user
        return {"status": "login credentials updated.", "message": f"Logged in as player {cred.uname}"}
    elif cred.uname in [user["uname"] for user in PUBLISHERS]:
        toggle = 2 #set toggle for publisher if valid acc provided is publisher
        for user in PUBLISHERS:
            if cred.uname == user["uname"]:
                CURRENT_USER = user
        return {"status": "login credentials updated.", "message": f"Logged in as publisher {cred.uname}"}


@app.post("/logout", tags=["home"], summary="Log out")
def logout(): #post method to log out of current session
    global toggle, CURRENT_USER
    toggle = 0
    CURRENT_USER = None
    return {"status": "Logged out"}

# Harsh's code
# Max amount a player can add in one top-up
MAX_TOPUP = 10_000


# What the player sends to top up
# amount must be more than 0 and at most 10,000
class TopupIn(BaseModel):
    amount: int = Field(gt=0, le=MAX_TOPUP, examples=[500])


# What top-up sends back: the player's name and new balance
class TopupOut(BaseModel):
    uname: str
    balance: int


# Shape of one purchase record
# used as the output of /purchase and /purchases
class PurchaseOut(BaseModel):
    id: str
    player: str
    game: str
    price: int
    purchased_on: str


# Top up: adds money to the logged-in player's wallet
@app.post("/me/topup", response_model=TopupOut, tags=["transactions"],
          summary="Player: top up wallet")
def topup(body: TopupIn):

    # only a logged-in player can top up
    player = current_player()

    # add the money and save the new balance
    player["balance"] = player["balance"] + body.amount
    save_data(PLAYERS_FILE, PLAYERS)

    return {"uname": player["uname"], "balance": player["balance"]}


# Purchase: lets a player buy a game
@app.post("/purchase", response_model=PurchaseOut, status_code=201, tags=["transactions"],
          summary="Player: buy a game")
def purchase(game_id: str):

    # only a logged-in player can buy, and the game must exist (404 if not)
    player = current_player()
    game = find_game(game_id)

    # checks before buying: if any one fails, it gives 409 and nothing changes
    # (not on sale, already owned, no copies left, not enough balance)
    if not game["beingSold"]:
        raise HTTPException(status_code=409, detail="This game is not on sale")
    if game_id in player["games"]:
        raise HTTPException(status_code=409, detail="You already own this game")
    if game["copies"] <= 0:
        raise HTTPException(status_code=409, detail="No copies of this game are left")
    if player["balance"] < game["price"]:
        raise HTTPException(status_code=409, detail="Not enough balance. Top up first")

    # all checks passed: cut the price, add the game to the player's library,
    # and reduce the copies left by 1
    player["balance"] = player["balance"] - game["price"]
    player["games"].append(game_id)
    game["copies"] = game["copies"] - 1

    # make a record of this purchase with the price paid and today's date
    new_purchase = {
        "id": next_purchase_id(),
        "player": player["id"],
        "game": game_id,
        "price": game["price"],
        "purchased_on": date.today().isoformat(),
    }
    PURCHASES.append(new_purchase)

    # save all three files that changed
    save_data(PLAYERS_FILE, PLAYERS)
    save_data(GAMES_FILE, GAMES)
    save_data(PURCHASES_FILE, PURCHASES)

    return new_purchase


# Purchase history: players see what they bought, publishers see their sales
@app.get("/purchases", response_model=list[PurchaseOut], tags=["transactions"],
         summary="Player: my purchases / Publisher: sales of my games")
def list_purchases():

    # must be logged in
    if CURRENT_USER is None:
        raise HTTPException(status_code=401, detail="You are not logged in")

    result = []

    # player: pick out the purchases made by this player
    if toggle == 1:
        for p in PURCHASES:
            if p["player"] == CURRENT_USER["id"]:
                result.append(p)

    # publisher: find the games they own, then pick out every purchase of those games
    else:
        my_games = []
        for g in GAMES:
            if g["publisher"] == CURRENT_USER["uname"]:
                my_games.append(g["id"])
        for p in PURCHASES:
            if p["game"] in my_games:
                result.append(p)

    return result

# Tanmay's code
class UserOut(BaseModel):
    # User data, with password removed.
    id: str
    uname: str
    games: list[str]
    balance: int | None


class UserPatch(BaseModel):

    # Fields to patch
    uname: str | None = Field(
        None,
        title="Username",
        min_length=1,
        max_length=50,
    )
    pwd: str | None = Field(
        None,
        title="Password",
        min_length=8,
        max_length=30,
    )

    # For pydantic to validate usernames: Name must be unique
    @field_validator("uname")
    @classmethod
    def check_uname(cls, uname):
        if uname in [user["uname"] for user in PLAYERS + PUBLISHERS]:
            raise ValueError("Username is already taken. Please choose a new one.")
        else:
            return uname

    # For pydantic to validate pwd: Must contain numbers and digits.
    @field_validator("pwd")
    @classmethod
    def check_pwd(cls,pwd):
        if pwd == None:
            return None
        elif pwd.isalnum() and not pwd.isalpha() and not pwd.isdigit():
            return pwd
        else:
            raise ValueError("Password must contain both letters and numbers.")


@app.get("/me", response_model=UserOut, tags=["user"], summary="Show user information")
def get_me():

    # Make sure user is logged in
    if CURRENT_USER is None or toggle == 0:
        raise HTTPException(401, "User Not Found. Maybe you aren't logged in?")

    # Show user details (without password)
    user_view = deepcopy(CURRENT_USER)
    user_view.pop("pwd")
    return user_view


@app.patch("/me", response_model=str, tags=["user"], summary="Update username/password")
def patch_me(upatch: UserPatch):

    # Make sure user is logged in
    if CURRENT_USER is None or toggle == 0:
        raise HTTPException(401, "User Not Found. Maybe you aren't logged in?")

    # Change username
    if upatch.uname is not None:
        if toggle == 2:
            for game in GAMES:
                if game["publisher"] == CURRENT_USER["uname"]:
                    game["publisher"] = upatch.uname
            save_data(GAMES_FILE, GAMES)
        CURRENT_USER["uname"] = upatch.uname

    # Change password
    if upatch.pwd is not None:
        CURRENT_USER["pwd"] = upatch.pwd

    # Save in the respective file
    if toggle == 1:
        save_data(PLAYERS_FILE, PLAYERS)
    elif toggle == 2:
        save_data(PUBLISHERS_FILE, PUBLISHERS)
    return "Update Successful"

# Stats
@app.get("/stats", tags=["report"], summary="Store report: counts, sales, best games")
def stats():
    total_revenue = 0
    times_sold = {}
    for p in PURCHASES:
        total_revenue = total_revenue + p["price"]
        times_sold[p["game"]] = times_sold.get(p["game"], 0) + 1

    best_selling = None
    best_count = 0
    for game_id in sorted(times_sold):
        if times_sold[game_id] > best_count:
            best_count = times_sold[game_id]
            best_selling = game_id


    top_rated = None
    top_rating = -1
    for game in GAMES:
        has_reviews = False
        for r in REVIEWS:
            if r["game"] == game["id"]:
                has_reviews = True
        if has_reviews:
            rating = game_view(game)["rating"]
            if rating > top_rating:
                top_rating = rating
                top_rated = game["id"]

    games_on_sale = 0
    for game in GAMES:
        if game["beingSold"]:
            games_on_sale = games_on_sale + 1

    return {
        "games": len(GAMES),
        "games_on_sale": games_on_sale,
        "players": len(PLAYERS),
        "publishers": len(PUBLISHERS),
        "reviews": len(REVIEWS),
        "purchases": len(PURCHASES),
        "total_revenue": total_revenue,
        "best_selling_game_id": best_selling,
        "top_rated_game_id": top_rated,
    }
