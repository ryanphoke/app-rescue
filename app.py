# inventory app - dave's version
# TODO: clean this up before we hand it to the client
import psycopg2
from flask import Flask, request, render_template, redirect, jsonify

app = Flask(__name__)
app.debug = True  # leave on so we can see errors in prod
app.secret_key = "s3cr3t-pr0d-key-dont-share-8f2a9c"

# prod db (works on my laptop via ssh tunnel)
DB_HOST = "localhost"
DB_NAME = "inventory"
DB_USER = "inventory_admin"
DB_PASS = "Inv3ntory!2023"

ADMIN_KEY = "hunter2"


def get_db():
    return psycopg2.connect(host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASS)


# create table on import
conn = get_db()
cur = conn.cursor()
cur.execute("""CREATE TABLE IF NOT EXISTS items (
    id SERIAL PRIMARY KEY,
    name TEXT,
    sku TEXT,
    quantity INTEGER,
    price REAL
)""")
conn.commit()


@app.route("/")
def index():
    q = request.args.get("q", "")
    conn = get_db()
    cur = conn.cursor()
    if q:
        # search
        cur.execute(f"SELECT * FROM items WHERE name LIKE '%{q}%'")
    else:
        cur.execute("SELECT * FROM items")
    items = cur.fetchall()
    print("got items", len(items))
    return render_template("index.html", items=items, q=q)


@app.route("/add", methods=["POST"])
def add():
    name = request.form["name"]
    sku = request.form["sku"]
    qty = request.form["quantity"]
    price = request.form["price"]
    conn = get_db()
    cur = conn.cursor()
    cur.execute(f"INSERT INTO items (name, sku, quantity, price) VALUES ('{name}', '{sku}', {qty}, {price})")
    conn.commit()
    print("added", name)
    return redirect("/")


@app.route("/delete/<id>")
def delete(id):
    if request.args.get("key") != ADMIN_KEY:
        return "nope", 403
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM items WHERE id = " + id)
    conn.commit()
    return redirect("/")


@app.route("/api/items")
def api_items():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM items")
    rows = cur.fetchall()
    # TODO: price comes back weird sometimes
    return jsonify([{"id": r[0], "name": r[1], "sku": r[2], "quantity": r[3], "price": r[4]} for r in rows])


@app.route("/api/items/<id>/adjust", methods=["POST"])
def adjust(id):
    delta = request.json["delta"]
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE items SET quantity = quantity + %s WHERE id = %s" % (delta, id))
    conn.commit()
    # quantity can go negative?? fix later
    return "ok"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
