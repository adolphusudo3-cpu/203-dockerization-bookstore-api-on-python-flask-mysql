import time
from flask import Flask, jsonify, abort, request, make_response
from flaskext.mysql import MySQL

app = Flask(__name__)

app.config['MYSQL_DATABASE_HOST'] = 'database'
app.config['MYSQL_DATABASE_USER'] = 'clarusway'
app.config['MYSQL_DATABASE_PASSWORD'] = 'Clarusway_1'
app.config['MYSQL_DATABASE_DB'] = 'bookstore_db'
app.config['MYSQL_DATABASE_PORT'] = 3306

mysql = MySQL()
mysql.init_app(app)

def connect_db(retries=20, delay=3):
    for attempt in range(retries):
        try:
            conn = mysql.connect()
            conn.autocommit(True)
            return conn
        except Exception as exc:
            if attempt == retries - 1:
                raise exc
            time.sleep(delay)

connection = connect_db()
cursor = connection.cursor()

def init_bookstore_db():
    cursor.execute("SHOW TABLES LIKE 'books';")
    result = cursor.fetchone()
    if not result:
        books_table = """
        CREATE TABLE bookstore_db.books(
            book_id INT NOT NULL AUTO_INCREMENT,
            title VARCHAR(100) NOT NULL,
            author VARCHAR(100),
            is_sold BOOLEAN NOT NULL DEFAULT 0,
            PRIMARY KEY (book_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """
        data = """
        INSERT INTO bookstore_db.books (title, author, is_sold)
        VALUES
            ("Where the Crawdads Sing", "Delia Owens", 1),
            ("The Vanishing Half: A Novel", "Brit Bennett", 0),
            ("1st Case", "James Patterson, Chris Tebbetts", 0);
        """
        cursor.execute(books_table)
        cursor.execute(data)

def get_all_books():
    cursor.execute("SELECT * FROM books;")
    rows = cursor.fetchall()
    return [
        {'book_id': r[0], 'title': r[1], 'author': r[2], 'is_sold': bool(r[3])}
        for r in rows
    ]

def find_book(book_id):
    cursor.execute("SELECT * FROM books WHERE book_id = %s;", (book_id,))
    row = cursor.fetchone()
    if row is None:
        return None
    return {'book_id': row[0], 'title': row[1], 'author': row[2], 'is_sold': bool(row[3])}

def insert_book(title, author):
    cursor.execute(
        "INSERT INTO books (title, author) VALUES (%s, %s);",
        (title, author),
    )
    cursor.execute("SELECT * FROM books WHERE book_id = %s;", (cursor.lastrowid,))
    row = cursor.fetchone()
    return {'book_id': row[0], 'title': row[1], 'author': row[2], 'is_sold': bool(row[3])}

def change_book(book):
    cursor.execute(
        "UPDATE books SET title = %s, author = %s, is_sold = %s WHERE book_id = %s;",
        (book['title'], book['author'], int(book['is_sold']), book['book_id']),
    )
    cursor.execute("SELECT * FROM books WHERE book_id = %s;", (book['book_id'],))
    row = cursor.fetchone()
    return {'book_id': row[0], 'title': row[1], 'author': row[2], 'is_sold': bool(row[3])}

def remove_book(book):
    cursor.execute("DELETE FROM books WHERE book_id = %s;", (book['book_id'],))
    cursor.execute("SELECT * FROM books WHERE book_id = %s;", (book['book_id'],))
    return cursor.fetchone() is None

@app.route('/')
def home():
    return "Welcome to Callahan's Bookstore API Service"

@app.route('/books', methods=['GET'])
def get_books():
    return jsonify({'books': get_all_books()})

@app.route('/books/<int:book_id>', methods=['GET'])
def get_book(book_id):
    book = find_book(book_id)
    if book is None:
        abort(404)
    return jsonify({'book found': book})

@app.route('/books', methods=['POST'])
def add_book():
    if not request.json or 'title' not in request.json:
        abort(400)
    book = insert_book(request.json['title'], request.json.get('author', ''))
    return jsonify({'newly added book': book}), 201

@app.route('/books/<int:book_id>', methods=['PUT'])
def update_task(book_id):
    book = find_book(book_id)
    if book is None:
        abort(404)
    if not request.json:
        abort(400)
    book['title'] = request.json.get('title', book['title'])
    book['author'] = request.json.get('author', book['author'])
    book['is_sold'] = int(request.json.get('is_sold', int(book['is_sold'])))
    return jsonify({'updated task': change_book(book)})

@app.route('/books/<int:book_id>', methods=['DELETE'])
def delete_book(book_id):
    book = find_book(book_id)
    if book is None:
        abort(404)
    return jsonify({'result': remove_book(book)})

@app.errorhandler(404)
def not_found(error):
    return make_response(jsonify({'error': 'Not found'}), 404)

@app.errorhandler(400)
def bad_request(error):
    return make_response(jsonify({'error': 'Bad request'}), 400)

init_bookstore_db()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
