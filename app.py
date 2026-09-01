import os
from flask import Flask, jsonify, render_template, request
import pymysql
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

def get_db_connection():
    return pymysql.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", 3306)),
        user=os.environ.get("DB_USER", "admin"),
        password=os.environ.get("DB_PASSWORD", ""),
        db=os.environ.get("DB_NAME", "devprojdb"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )

@app.route("/health")
def health():
    return "Up & Running"

@app.route("/create_table")
def create_table():
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS example_table (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(255) NOT NULL
        )
    """)
    connection.commit()
    connection.close()
    return "Table created successfully"

@app.route("/insert_record", methods=["POST"])
def insert_record():
    name = request.json["name"]
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("INSERT INTO example_table (name) VALUES (%s)", (name,))
    connection.commit()
    connection.close()
    return "Record inserted successfully"

@app.route("/data")
def data():
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("SELECT * FROM example_table")
    result = cursor.fetchall()
    connection.close()
    return jsonify(result)

@app.route("/data/<int:record_id>", methods=["DELETE"])
def delete_record(record_id):
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM example_table WHERE id = %s", (record_id,))
    connection.commit()
    connection.close()
    return "Record deleted successfully"

@app.route("/data/<int:record_id>", methods=["PATCH"])
def update_record(record_id):
    name = request.json["name"]
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute("UPDATE example_table SET name = %s WHERE id = %s", (name, record_id))
    connection.commit()
    connection.close()
    return "Record updated successfully"

@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")
