import json
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
app = FastAPI(title = "Library API")

initial books = [ 

    {"id": 1, "title": "Wings of Fire", "author": "A. P. J. Abdul Kalam", "year": 1999, "available": True}, 

    {"id": 2, "title": "The Discovery of India", "author": "Jawaharlal Nehru", "year": 1946, "available": True}, 

    {"id": 3, "title": "Train to Pakistan", "author": "Khushwant Singh", "year": 1956, "available": False}, 

    {"id": 4, "title": "The God of Small Things", "author": "Arundhati Roy", "year": 1997, "available": True}, 

]
def save_books():
    with open

def load_books()
class Book(BaseModel):
    title: str = Field(min_length=1, max_length=100, examples="Malgudi Days")
    author: str = Field(min_length=1, max_length=50)
    year: int = Field(ge=0, le=2100)

@app.post("/books", status_code= 201, response_model= Book)
def add_book(body: Book):
    new_id = max((book["id"] for book in books), default=0) + 1
    book = {"id": new_id, "title": body.title, "author": body.author, "year": body.year, "available": True}
    books.append(book)

    return book



#helper function(has no endpoint)
def find_position(book_id):
    for position in range(len(books)):
        if books[position]["id"] == book_id:
            return position
    raise HTTPException(status_code=404, detail="Book not found")

@app.get("/books/{book_id}", response_model=Book,summary="Get one book with the book id")
def get_book(book_id: int):
    return books[find_position(book_id)]



@app.put("/books/{book_id}", response_model=Book, summary="Replace a book")
def replace_book(book_id: int, body: Book):
    position = find_position(book_id)
    books[position] = {"id": book_id, "title": body.title, "author": body.author, "year": body.year, "available": True}
    return books[position]



@app.get("/books", response_model=list[Book], summary= "List of books")
def list_books(author: str | None = None, year_after: int = 1800):
    result = []
    for book in books:
        if author is not None and author.lower() not in book["author"].lower():
            continue
        if book["year"] <= year_after:
            continue
        result.append(book)
    return result



@app.delete("/books/{book_id}", status_code=204, summary="Delete a book")
def delete_book(book_id: int):
    position = find_position(book_id)
    books.pop(position)



class BookUpdate(BaseModel):
    title: str | None = Field(min_length=1, max_length=100, examples= "Malgudi Days")
    author: str | None = Field(min_length=1, max_length=50)
    year: int| None = Field(ge=0, le=2100)

@app.patch("/books/{book_id}", response_model=Book, summary="Change some fields of a book")
def update_book(book_id: int, body: BookUpdate):
    position = find_position(book_id)
    changes = body.model_dump(exclude_none=True)

    for key, value in changes.items():
        books[position][key] = value
    return books[position]
