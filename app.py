import mysql.connector
from flask import Flask, jsonify, request, render_template

app = Flask(__name__)

# ===================== DATABASE CONNECTION =====================

def get_connection():
    """Connect to Filess.io MySQL"""
    try:
        return mysql.connector.connect(
            host="58asqk.h.filess.io",
            user="ticket booking_settlerswe",
            password="c91c5ae60c6f937002193e19fb459dfdcca1a44c",
            database="ticket booking_settlerswe",
            port=3307
        )
    except mysql.connector.Error as err:
        print(f"Database connection error: {err} - app.py:19")
        return None

# ===================== DATABASE SETUP =====================

def setup_database():
    db = get_connection()
    if not db:
        print("❌ Could not connect to DB. - app.py:27")
        return

    try:
        cursor = db.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                movie_id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(100),
                price DECIMAL(10,2),
                available_seats INT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                booking_id INT AUTO_INCREMENT PRIMARY KEY,
                user_name VARCHAR(100),
                movie_id INT,
                num_tickets INT,
                total_amount DECIMAL(10,2),
                booking_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (movie_id) REFERENCES movies(movie_id)
            )
        """)

        cursor.execute("SELECT COUNT(*) FROM movies")
        if cursor.fetchone()[0] == 0:
            cursor.executemany("""
                INSERT INTO movies (title, price, available_seats)
                VALUES (%s, %s, %s)
            """, [
                ("LEO", 200, 50),
                ("ARASAN", 180, 30),
                ("VADACHENNAI", 150, 40),
                ("MASTER", 220, 60)
            ])
            db.commit()
            print("✅ Added sample movies.")

    except Exception as e:
        print("⚠️ Setup error:", e)
    finally:
        db.close()

setup_database()

# ===================== ROUTES =====================

@app.route('/')
def home():
    """Serve frontend"""
    return render_template('index.html')


# ---------- Get Movies ----------
@app.route('/api/movies', methods=['GET'])
def get_movies():
    db = get_connection()
    if not db:
        return jsonify({"success": False, "message": "DB connect fail"}), 500

    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT movie_id AS id, title, price, available_seats FROM movies")
        return jsonify(cursor.fetchall())
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()


# ---------- Book Ticket + Show Booking Status ----------
@app.route('/api/book', methods=['POST'])
def book_ticket():
    data = request.get_json()
    name = data.get('name')
    movie_id = data.get('movie_id')
    num_tickets = data.get('num_tickets')

    if not all([name, movie_id, num_tickets]):
        return jsonify({"success": False, "message": "Missing data"}), 400

    db = get_connection()
    if not db:
        return jsonify({"success": False, "message": "DB connect fail"}), 500

    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM movies WHERE movie_id = %s", (movie_id,))
        movie = cursor.fetchone()
        if not movie:
            return jsonify({"success": False, "message": "Invalid Movie ID"}), 404

        if int(num_tickets) > movie["available_seats"]:
            return jsonify({"success": False, "message": "Not enough seats available"}), 400

        total = movie["price"] * int(num_tickets)

        cursor.execute("""
            INSERT INTO bookings (user_name, movie_id, num_tickets, total_amount)
            VALUES (%s, %s, %s, %s)
        """, (name, movie_id, num_tickets, total))

        cursor.execute("""
            UPDATE movies SET available_seats = available_seats - %s WHERE movie_id = %s
        """, (num_tickets, movie_id))

        db.commit()
        booking_id = cursor.lastrowid

        # Fetch booking details immediately
        cursor.execute("""
            SELECT b.booking_id, b.user_name, m.title, b.num_tickets, b.total_amount, b.booking_time
            FROM bookings b
            JOIN movies m ON b.movie_id = m.movie_id
            WHERE b.booking_id = %s
        """, (booking_id,))
        booking = cursor.fetchone()

        return jsonify({
            "success": True,
            "message": "Booking successful!",
            "booking": booking
        })

    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()


# ---------- Get Booking by ID ----------
@app.route('/api/booking/<int:booking_id>', methods=['GET'])
def get_booking(booking_id):
    db = get_connection()
    if not db:
        return jsonify({"success": False, "message": "DB connect fail"}), 500

    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT b.booking_id, b.user_name, m.title, b.num_tickets, b.total_amount, b.booking_time
            FROM bookings b
            JOIN movies m ON b.movie_id = m.movie_id
            WHERE b.booking_id = %s
        """, (booking_id,))
        booking = cursor.fetchone()
        if not booking:
            return jsonify({"success": False, "message": "Booking not found"}), 404

        return jsonify({"success": True, "booking": booking})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        db.close()


if __name__ == '__main__':
    print("🚀 Server running at http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
