import random
from datetime import datetime, timedelta
from faker import Faker

fake = Faker()
Faker.seed(42)
random.seed(42)

# Configuration
NUM_CUSTOMERS = 50
NUM_PRODUCTS = 30
NUM_ORDERS = 200
CATEGORIES = ['Electronics', 'Clothing', 'Home & Kitchen', 'Books', 'Sports']

# Generate Products first
products_data = []
product_names_by_category = {
    'Electronics': ['Smartphone X', 'Laptop Pro', 'Wireless Earbuds', 'Smart Watch', 'Bluetooth Speaker', '4K Monitor'],
    'Clothing': ['Classic T-Shirt', 'Slim Fit Jeans', 'Leather Jacket', 'Running Shoes', 'Wool Sweater', 'Summer Dress'],
    'Home & Kitchen': ['Coffee Maker', 'Air Fryer', 'Blender', 'Chef Knife Set', 'Ceramic Pan', 'Vacuum Cleaner'],
    'Books': ['Sci-Fi Novel', 'History of Art', 'Python Programming', 'Cooking Masterclass', 'Mystery Thriller', 'Self-Improvement Guide'],
    'Sports': ['Yoga Mat', 'Dumbbell Set', 'Water Bottle', 'Tennis Racket', 'Camping Tent', 'Backpack']
}

for i in range(1, NUM_PRODUCTS + 1):
    category = random.choice(CATEGORIES)
    name = random.choice(product_names_by_category[category])
    # Append index to ensure name uniqueness
    name = f"{name} #{i}"
    price = round(random.uniform(5.99, 1299.99), 2)
    stock = random.randint(10, 500)
    products_data.append({
        'id': i,
        'name': name,
        'category': category,
        'price': price,
        'stock_quantity': stock
    })

# Generate Customers
customers_data = []
countries = ['USA', 'Canada', 'UK', 'Germany', 'France', 'Australia', 'Japan', 'India']
for i in range(1, NUM_CUSTOMERS + 1):
    name = fake.name()
    email = fake.unique.email()
    # signup within the last year but before the last 90 days
    signup_days_ago = random.randint(95, 365)
    signup_date = datetime.now() - timedelta(days=signup_days_ago)
    country = random.choice(countries)
    customers_data.append({
        'id': i,
        'name': name,
        'email': email,
        'signup_date': signup_date.strftime('%Y-%m-%d %H:%M:%S+00'),
        'country': country
    })

# Generate Orders & Order Items
orders_data = []
order_items_data = []
order_id_counter = 1
order_item_id_counter = 1

status_options = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']

# Spanning the full 90-day window evenly
for order_days_ago in range(90, -1, -1):
    # Realistic volume per day (10 to 20 orders)
    num_orders_today = random.randint(10, 20)
    for _ in range(num_orders_today):
        customer = random.choice(customers_data)
        
        # Distribute orders throughout the day evenly
        order_date_base = datetime.now() - timedelta(days=order_days_ago)
        random_seconds = random.randint(0, 86399)
        order_date = order_date_base.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(seconds=random_seconds)
        
        # status logic based on order age
        if order_days_ago < 2:
            status = random.choices(status_options, weights=[0.4, 0.4, 0.1, 0.05, 0.05])[0]
        elif order_days_ago < 7:
            status = random.choices(status_options, weights=[0.1, 0.2, 0.5, 0.15, 0.05])[0]
        else:
            status = random.choices(status_options, weights=[0.01, 0.01, 0.03, 0.85, 0.10])[0]

        num_items = random.randint(1, 5)
        selected_products = random.sample(products_data, num_items)
        
        total_amount = 0.0
        items_for_order = []
        
        for prod in selected_products:
            quantity = random.randint(1, 4)
            unit_price = prod['price']
            total_amount += round(quantity * unit_price, 2)
            
            items_for_order.append({
                'id': order_item_id_counter,
                'order_id': order_id_counter,
                'product_id': prod['id'],
                'quantity': quantity,
                'unit_price': unit_price
            })
            order_item_id_counter += 1
            
        orders_data.append({
            'id': order_id_counter,
            'customer_id': customer['id'],
            'order_date': order_date.strftime('%Y-%m-%d %H:%M:%S+00'),
            'status': status,
            'total_amount': round(total_amount, 2)
        })
        order_items_data.extend(items_for_order)
        order_id_counter += 1

# Generate SQL seed file content
sql_lines = [
    "-- seed.sql",
    "-- Realistic mock seed data for testing and local development",
    "",
    "TRUNCATE customers, products, orders, order_items RESTART IDENTITY CASCADE;",
    "",
    "-- 1. Populate Customers"
]

for cust in customers_data:
    # Escape single quotes in customer name
    safe_name = cust['name'].replace("'", "''")
    sql_lines.append(
        f"INSERT INTO customers (id, name, email, signup_date, country) VALUES "
        f"({cust['id']}, '{safe_name}', '{cust['email']}', '{cust['signup_date']}', '{cust['country']}');"
    )

sql_lines.append("")
sql_lines.append("-- 2. Populate Products")
for prod in products_data:
    safe_name = prod['name'].replace("'", "''")
    sql_lines.append(
        f"INSERT INTO products (id, name, category, price, stock_quantity) VALUES "
        f"({prod['id']}, '{safe_name}', '{prod['category']}', {prod['price']}, {prod['stock_quantity']});"
    )

sql_lines.append("")
sql_lines.append("-- 3. Populate Orders")
for ord in orders_data:
    sql_lines.append(
        f"INSERT INTO orders (id, customer_id, order_date, status, total_amount) VALUES "
        f"({ord['id']}, {ord['customer_id']}, '{ord['order_date']}', '{ord['status']}', {ord['total_amount']});"
    )

sql_lines.append("")
sql_lines.append("-- 4. Populate Order Items")
for item in order_items_data:
    sql_lines.append(
        f"INSERT INTO order_items (id, order_id, product_id, quantity, unit_price) VALUES "
        f"({item['id']}, {item['order_id']}, {item['product_id']}, {item['quantity']}, {item['unit_price']});"
    )

sql_lines.append("")
sql_lines.append("-- 5. Reset serial sequences to avoid conflicts on future inserts")
sql_lines.append("SELECT setval('customers_id_seq', (SELECT MAX(id) FROM customers));")
sql_lines.append("SELECT setval('products_id_seq', (SELECT MAX(id) FROM products));")
sql_lines.append("SELECT setval('orders_id_seq', (SELECT MAX(id) FROM orders));")
sql_lines.append("SELECT setval('order_items_id_seq', (SELECT MAX(id) FROM order_items));")

# Write to seed.sql
with open("sql/seed.sql", "w") as f:
    f.write("\n".join(sql_lines))

print("Successfully generated sql/seed.sql with random data!")
