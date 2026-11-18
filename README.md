# python-project-sem1
this is gonna be the most efficient project to earn full in history.

### API Endpoints Checklist

- [ ] `GET /` — All: Returns Hello
- [ ] `GET /health` — All
- [ ] `POST /create` — All
- [ ] `POST /login` — All

#### Games
- [ ] `POST /games` — Publisher: Publish a game
- [ ] `PATCH /games/{game_id}` — Publisher: Update a game
- [ ] `DELETE /games/{game_id}` — Publisher: Delete a game
- [ ] `GET /games` — All: List all games
- [ ] `GET /games/{game_id}` — All: Get game details
- [ ] `POST /games/{game_id}/review` — Player: Submit a review
- [ ] `GET /games/{game_id}/reviews` — All: Get game reviews

#### User Profile
- [ ] `PATCH /me` — Player or Publisher: Update profile
- [ ] `GET /me` — Player or Publisher: View profile

#### Transactions
- [ ] `POST /me/topup` — Player: Top up wallet
- [ ] `POST /purchase?game_id=` — Player: Purchase a game
- [ ] `GET /purchases` — 
  - Player: View purchased games
  - Publisher: View sales of published games
