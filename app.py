
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from html import escape

from database import initialize_database, connect_db


class FoodOrderingHandler(BaseHTTPRequestHandler):

    def send_page(self, content, status=200):
        page = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Food Ordering System</title>
            <link rel="stylesheet" href="/style.css">
        </head>
        <body>
            {content}
        </body>
        </html>
        """

        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode("utf-8"))

    def send_message(self, title, message, status=400):
        content = f"""
        <div class="confirmation">
            <h1>{escape(title)}</h1>
            <p>{escape(message)}</p>
            <a href="/">Back to Menu</a>
        </div>
        """
        self.send_page(content, status)

    def do_GET(self):

        if self.path == "/style.css":
            try:
                with open("style.css", "rb") as file:
                    css = file.read()

                self.send_response(200)
                self.send_header("Content-Type", "text/css")
                self.end_headers()
                self.wfile.write(css)

            except FileNotFoundError:
                self.send_error(404, "CSS file not found")

            return

        connection = connect_db()

        meals = connection.execute(
            "SELECT * FROM meals ORDER BY id"
        ).fetchall()

        connection.close()

        meal_cards = ""

        for meal in meals:
            meal_cards += f"""
            <div class="meal-card">
                <h3>{escape(meal['name'])}</h3>
                <p>{escape(meal['description'] or '')}</p>
                <strong>${meal['price']:.2f}</strong>

                <label>Quantity:</label>

                <input
                    type="number"
                    name="meal_{meal['id']}"
                    value="0"
                    min="0"
                    max="20"
                >
            </div>
            """

        content = f"""
        <header>
            <h1>Food Ordering System</h1>
            <p>Order your favorite meals online</p>
        </header>

        <main>
            <h2>Our Menu</h2>

            <form method="POST" action="/order">

                <div class="menu">
                    {meal_cards}
                </div>

                <section class="order-form">

                    <h2>Customer Information</h2>

                    <label>Your Name</label>
                    <input
                        type="text"
                        name="customer_name"
                        required
                    >

                    <label>Phone Number</label>
                    <input
                        type="tel"
                        name="phone"
                        required
                    >

                    <label>Delivery Address</label>
                    <textarea
                        name="address"
                        required
                    ></textarea>

                    <button type="submit">
                        Submit Order
                    </button>

                </section>

            </form>
        </main>

        <footer>
            <p>Food Ordering System - Student Project</p>
        </footer>
        """

        self.send_page(content)

    def do_POST(self):

        if self.path != "/order":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))

            if length > 10000:
                self.send_error(413, "Request too large")
                return

            body = self.rfile.read(length).decode("utf-8")
            data = parse_qs(body)

            customer_name = data.get(
                "customer_name", [""]
            )[0].strip()

            phone = data.get(
                "phone", [""]
            )[0].strip()

            address = data.get(
                "address", [""]
            )[0].strip()

            if not customer_name or not phone or not address:
                self.send_message(
                    "Missing Information",
                    "Please complete all customer fields."
                )
                return

            connection = connect_db()

            meals = connection.execute(
                "SELECT * FROM meals ORDER BY id"
            ).fetchall()

            selected_items = []
            total = 0

            for meal in meals:

                quantity_text = data.get(
                    f"meal_{meal['id']}", ["0"]
                )[0]

                try:
                    quantity = int(quantity_text)
                except ValueError:
                    connection.close()
                    self.send_message(
                        "Invalid Quantity",
                        "Please enter a valid meal quantity."
                    )
                    return

                if quantity < 0 or quantity > 20:
                    connection.close()
                    self.send_message(
                        "Invalid Quantity",
                        "Meal quantity must be between 0 and 20."
                    )
                    return

                if quantity > 0:

                    subtotal = meal["price"] * quantity
                    total += subtotal

                    selected_items.append(
                        (meal["id"], quantity, meal["price"])
                    )

            if not selected_items:
                connection.close()
                self.send_message(
                    "Please select at least one meal.",
                    "You must choose at least one meal before submitting your order."
                )
                return

            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO orders
                (customer_name, phone, address, total)
                VALUES (?, ?, ?, ?)
            """, (
                customer_name,
                phone,
                address,
                total
            ))

            order_id = cursor.lastrowid

            for meal_id, quantity, price in selected_items:

                cursor.execute("""
                    INSERT INTO order_items
                    (order_id, meal_id, quantity, price)
                    VALUES (?, ?, ?, ?)
                """, (
                    order_id,
                    meal_id,
                    quantity,
                    price
                ))

            connection.commit()
            connection.close()

            content = f"""
            <div class="confirmation">

                <h1>Thank You, {escape(customer_name)}!</h1>

                <h2>Your order has been received.</h2>

                <p>Order Number: {order_id}</p>

                <p>Total Amount: ${total:.2f}</p>

                <a href="/">Back to Menu</a>

            </div>
            """

            self.send_page(content)

        except Exception as error:
            print("Error:", error)

            self.send_message(
                "Something Went Wrong",
                "Please try again later.",
                500
            )


if __name__ == "__main__":

    initialize_database()

    server = HTTPServer(
        ("127.0.0.1", 8000),
        FoodOrderingHandler
    )

    print("Food Ordering System is running!")
    print("Open http://localhost:8000 in your browser")

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()
