
import sqlite3

DB_NAME = "khetse.db"


# 1. Database connection
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


# 2. Create database tables
def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS farmers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            village TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            address TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            quantity REAL NOT NULL,
            quality TEXT,
            min_qty REAL DEFAULT 1,
            farmer_name TEXT,
            village TEXT,
            phone TEXT,
            image TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            product_id INTEGER,
            quantity REAL,
            total_price REAL,
            payment_method TEXT,
            status TEXT DEFAULT 'Pending',
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()
    print("Database tables created successfully!")


# 3. Insert sample products
def insert_sample_products():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM products")

    if cursor.fetchone()[0] == 0:

        products = [
            ("Tomatoes", "Vegetables", 30, 100, "Premium Fresh", 5,
             "Ramesh Kumar", "Karimnagar", "9000000001", "tomato.jpg"),

            ("Potatoes", "Vegetables", 25, 200, "Grade A", 10,
             "Suresh Reddy", "Warangal", "9000000002", "potato.jpg"),

            ("Onions", "Vegetables", 35, 150, "Fresh Quality", 5,
             "Anil Kumar", "Nizamabad", "9000000003", "onion.jpg"),

            ("Carrots", "Vegetables", 40, 80, "Premium Quality", 5,
             "Venkat Rao", "Siddipet", "9000000004", "carrot.jpg"),

            ("Spinach", "Vegetables", 20, 60, "Fresh Organic", 2,
             "Lakshmi Devi", "Jagtial", "9000000005", "spinach.jpg"),

            ("Mangoes", "Fruits", 80, 100, "Naturally Ripened", 5,
             "Srinivas Rao", "Khammam", "9000000006", "mango.jpg"),

            ("Bananas", "Fruits", 45, 120, "Fresh Quality", 5,
             "Kavitha", "Karimnagar", "9000000007", "banana.jpg"),

            ("Apples", "Fruits", 120, 75, "Premium Quality", 5,
             "Mahesh Goud", "Medak", "9000000008", "apple.jpg"),

            ("Grapes", "Fruits", 90, 90, "Fresh and Sweet", 5,
             "Rajesh Yadav", "Nalgonda", "9000000009", "grapes.jpg"),

            ("Papaya", "Fruits", 35, 110, "Naturally Ripened", 5,
             "Praveen Kumar", "Sangareddy", "9000000010", "papaya.jpg")
        ]

        cursor.executemany("""
            INSERT INTO products
            (name, category, price, quantity, quality,
             min_qty, farmer_name, village, phone, image)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, products)

    conn.commit()
    conn.close()
    print("Sample products inserted successfully!")


# 4. Get all products
def get_products(category=None):
    conn = get_db()

    if category and category != "All":
        rows = conn.execute(
            "SELECT * FROM products WHERE category = ?",
            (category,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM products"
        ).fetchall()

    result = [dict(row) for row in rows]
    conn.close()

    return result


# 5. Add a new product
def add_product(name, category, price, quantity, quality,
                min_qty, farmer_name, village, phone, image):

    conn = get_db()

    conn.execute("""
        INSERT INTO products
        (name, category, price, quantity, quality,
         min_qty, farmer_name, village, phone, image)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        name, category, price, quantity, quality,
        min_qty, farmer_name, village, phone, image
    ))

    conn.commit()
    conn.close()


# 6. Update product quantity
def update_quantity(product_id, new_quantity):
    conn = get_db()

    conn.execute(
        "UPDATE products SET quantity = ? WHERE id = ?",
        (new_quantity, product_id)
    )

    conn.commit()
    conn.close()


# 7. Run database
if __name__ == "__main__":
    init_db()
    insert_sample_products()

    products = get_products()

    print("\nKhetSe Products:")
    for product in products:
        print(
            product["name"],
            "- Rs.", product["price"], "/kg",
            "- Available:", product["quantity"], "kg",
            "- Farmer:", product["farmer_name"]
        )

    print("\nTotal products:", len(products))
    print("KhetSe database setup completed!")
