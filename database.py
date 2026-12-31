
import sqlite3

DATABASE_NAME = "food_ordering.db"


def connect_db():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS meals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            total REAL NOT NULL,
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            meal_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (meal_id) REFERENCES meals(id)
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM meals")
    meal_count = cursor.fetchone()[0]

    if meal_count == 0:
        meals = [
            ("Chicken Burger", "Grilled chicken burger", 5.00),
            ("Beef Burger", "Classic beef burger", 6.00),
            ("Pizza", "Cheese and tomato pizza", 8.00),
            ("Chicken Sandwich", "Fresh chicken sandwich", 4.50),
            ("French Fries", "Crispy golden fries", 2.50),
            ("Fresh Juice", "Fresh seasonal juice", 3.00)
        ]

        cursor.executemany("""
            INSERT INTO meals (name, description, price)
            VALUES (?, ?, ?)
        """, meals)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully!")
