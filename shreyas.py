import json
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

app = FastAPI(
    title="Game Management API",
    description="",
    version="1.0",
)

# Defaults (starters)

# Test your code's functionality with players, publishers, and users that aren't logged in
# 0 -> not logged in
# 1 -> Player
# 2 -> Publisher
global mode = 0

default_game = {
    "id": "game1",
    "title": "Lord of the Mysteries",
    "publisher": "",
    "price": 0,
    "copies": 1_000_000,
    "beingSold": False,
    "description": "i like moomos and niggets.",
    "year": 2020
    "owned by": [default_player["id"]]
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
}
default_review = {
    "id": "rev1",
    "game": default_game["id"],
    "player": default_player["id"],
    "description": "the game is ass fuck. dont buy.",
    "rating": 5.0,
}

PLAYERS = [default_player]
PUBLISHERS = [default_publisher]
GAMES = [default_game]
REVIEWS = [default_review]
default_game["publisher"] = default_publisher["uname"]

def save_data(path, data):
    """Write a whole list into a JSON file (replacing what was there)."""
    dir_name = os.path.dirname(path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def load_data(path, starter):
    """Read a list from a JSON file. If the file does not exist yet, create it
    from `starter` (a copy, so that the starter list itself never changes)."""
    if not os.path.exists(path):
        starting_list = []
        for item in starter:
            starting_list.append(dict(item))
        save_data(path, starting_list)
        return starting_list
    # EXCEPTION HANDLING (a later class): if the file is damaged, json.load
    # crashes here. A try/except around this block is where you will handle it.
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


CURRENT_USER = None
match mode:
    case 1:
        CURRENT_USER = default_player
    case 2:
        CURRENT_USER = default_publisher

# Load everything ONCE when the server starts. From now on these three lists
# are the working copy; every change is also saved to its file.
# We will use these default paths:
# data/players.json
# data/publishers.json
# data/games.json
# data/reviews.json
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

PLAYERS = load_data(os.path.join(DATA_DIR, "players.json"), PLAYERS)
PUBLISHERS = load_data(os.path.join(DATA_DIR, "publishers.json"), PUBLISHERS)
GAMES = load_data(os.path.join(DATA_DIR, "games.json"), GAMES)
REVIEWS = load_data(os.path.join(DATA_DIR, "reviews.json"), REVIEWS)

#Classes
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

# helper functions (write your own ;] )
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


def parse_range(val, is_float=False):
    if not val:
        return None, None
    val = str(val).strip()
    step = 0.01 if is_float else 1
    to_num = float if is_float else int
    if val.startswith(">="):
        return to_num(val[2:].strip()), None
    elif val.startswith("<="):
        return None, to_num(val[2:].strip())
    elif val.startswith(">"):
        return to_num(val[1:].strip()) + step, None
    elif val.startswith("<"):
        return None, to_num(val[1:].strip()) - step
    elif val.startswith("=="):
        v = to_num(val[2:].strip())
        return v, v
    elif val.startswith("="):
        v = to_num(val[1:].strip())
        return v, v
    else:
        v = to_num(val)
        return v, v


#helper fucntions and classes(create your own ;])
class UserIn(BaseModel):
    id: int = max([user["id"] for user in PLAYERS+PUBLISHERS]) + 1
    uname: str = Field(min_length=1, max_length=50, examples=["Roronoa Thunder"])
    pwd: str = Field(min_length=8, max_length=20)
    balance: int | None = Field(None, ge=0)
    games: list[int]

class UserLogin(BaseModel):
    uname: str = Field(min_length=1, max_length=50, examples=["Roronoa Thunder"])
    pwd: str = Field(min_length=8, max_length=20)


@field_validator("uname")
    @classmethod
    def check_uname(cls, uname):
        if uname in [user["uname"] for user in PLAYERS + PUBLISHERS]:
            raise ValueError("Username is already taken. Please choose a new one.")
        else:
            return uname


@field_validator("pwd")
    @classmethod
    def check_pwd(cls, pwd):
        if pwd == None:
            return None
        elif not(pwd.isalpha()) and not(pwd.isnum()) and pwd.isalnum():
            return pwd
        else:
            raise ValueError("Password must contain both letters and numbers.")

def create_player(user: UserIn):
    player = {"id": user.id, 
              "uname": user.uname, 
              "pwd" = user.pwd, 
              "balance" = user.balance,
              "games" = user.games
              }
    PLAYERS.append(player)
    return player

def create_publisher(user: UserIn):
    publisher = {"id": user.id, 
              "uname": user.uname, 
              "pwd" = user.pwd, 
              "games" = user.games
              }
    PUBLISHERS.append(publisher)
    return publisher


def isSubstring(full, search) -> bool:
    full = " ".join(full.split())
    search = " ".join(search.split())

    return search in full

# actual shit
@app.get("/", tags=["home"])
def greet():
    if mode == 0:
        user = "guest"
    else:
        user = CURRENT_USER["uname"]
    return "Hi There, I am healthy wealthy & wise! and you are " + user + " i hope"


@app.get("/health", status_code=200, tags=["home"], summary="checks server health.")
def health():
    return {"status" : "ok"}


@app.post("/create",status_code = 201, tags=["home"], summary = "signing up new users.")
def create(mode: int, user: UserIn):
    if mode == 1:
        new_player = create_player(user)
        CURRENT_USER = new_player
        return {"status": "user has been signed up."}

    elif mode == 2:
        new_publisher = create_publisher(user)
        CURRENT_USER = new_publisher
        return {"status": "user has been signed up."}

    else:
        raise HHTPException(422, "invalid mode. use '1' for player and '2' for publisher.")
    

@app.post("/login", status_code=200, response_model=Login, tags=["home"], summary = "login to a exisitng ID.")
def login(cred: Login):
    if cred.uname not in [user["uname"] for user in PLAYERS+PUBLISHERS]:
        raise HTTPException(404, "Invalid credentials. Username not found.")
    elif (cred.uname, cred.pwd) not in [(user["uname"], user["pwd"]) for user in PLAYERS+PUBLISHERS]:
        raise HTTPException(422, "Invalid credentials. Username and password do not match.")
    elif cred.uname in [user["uname"] for user in PLAYERS]:
        mode = 1
        for user in PLAYERS:
            if (cred.uname == user["uname"]):
                CURRENT_USER = user
        return {"status": "login credentials updated."}
    elif cred.uname in [user["uname"] for user in PUBLISHERS]:
        mode = 2
        for user in PUBLISHERS:
            if (cred.uname == user["uname"]):
                CURRENT_USER = user
        return {"status": "login credentials updated."}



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
        if search is not None and not isSubstring(item["title"].lower(), search.lower()):
            continue
        result.append(item)
    return result

@app.get("/games/{game_id}", response_model=GameOut, tags=["games"], summary="get a game")
def get_game(game_id: str):
    for game in GAMES:
        if game["id"] == game_id:
            return game_view(game)
    raise HTTPException(status_code=404, detail="Game Not Found")
