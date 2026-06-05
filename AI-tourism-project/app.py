import os
from datetime import datetime

import requests
from bson import ObjectId
from bson.errors import InvalidId
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_from_directory, session
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-change-me")

mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(mongo_uri, serverSelectionTimeoutMS=1500)
db = client["tourism_ai_app"]
memory_store = {
    "users": [],
    "trip_requests": [],
    "bookings": [],
}


DESTINATIONS = {
    "Goa": {
        "tags": ["beach", "nightlife", "water sports", "food"],
        "places": [
            {"name": "Baga Beach", "type": "Beach", "time": "Morning", "cost": 500},
            {"name": "Fort Aguada", "type": "Heritage", "time": "Afternoon", "cost": 300},
            {"name": "Dudhsagar Falls", "type": "Nature", "time": "Full day", "cost": 1800},
        ],
        "hotels": [
            {"name": "Sea Breeze Inn", "price": 1800, "area": "Calangute", "rating": 4.2},
            {"name": "Palm Stay Resort", "price": 3200, "area": "Baga", "rating": 4.5},
        ],
        "restaurants": [
            {"name": "Coastal Spice", "cuisine": "Goan seafood", "area": "Baga", "avg_cost": 700},
            {"name": "Cafe Mandovi", "cuisine": "Cafe and snacks", "area": "Panjim", "avg_cost": 450},
        ],
        "safety": ["Use registered taxis at night.", "Avoid isolated beaches after dark.", "Emergency: 112"],
    },
    "Jaipur": {
        "tags": ["heritage", "culture", "shopping", "food"],
        "places": [
            {"name": "Amber Fort", "type": "Heritage", "time": "Morning", "cost": 600},
            {"name": "City Palace", "type": "Museum", "time": "Afternoon", "cost": 500},
            {"name": "Hawa Mahal", "type": "Landmark", "time": "Evening", "cost": 250},
        ],
        "hotels": [
            {"name": "Pink City Comfort", "price": 1500, "area": "MI Road", "rating": 4.1},
            {"name": "Royal Courtyard", "price": 2800, "area": "Amer Road", "rating": 4.4},
        ],
        "restaurants": [
            {"name": "Rajasthani Rasoi", "cuisine": "Rajasthani thali", "area": "C Scheme", "avg_cost": 550},
            {"name": "Lassi House", "cuisine": "Snacks and sweets", "area": "MI Road", "avg_cost": 250},
        ],
        "safety": ["Keep water with you in summer.", "Use verified guides at monuments.", "Emergency: 112"],
    },
    "Manali": {
        "tags": ["mountains", "adventure", "nature", "snow"],
        "places": [
            {"name": "Solang Valley", "type": "Adventure", "time": "Morning", "cost": 1200},
            {"name": "Hadimba Temple", "type": "Culture", "time": "Afternoon", "cost": 100},
            {"name": "Mall Road", "type": "Shopping", "time": "Evening", "cost": 400},
        ],
        "hotels": [
            {"name": "Himalayan Nest", "price": 1700, "area": "Old Manali", "rating": 4.3},
            {"name": "Snow Peak Retreat", "price": 3500, "area": "Log Huts", "rating": 4.6},
        ],
        "restaurants": [
            {"name": "Mountain Cafe", "cuisine": "Cafe and bakery", "area": "Old Manali", "avg_cost": 500},
            {"name": "Valley Dhaba", "cuisine": "North Indian", "area": "Mall Road", "avg_cost": 400},
        ],
        "safety": ["Check weather before adventure rides.", "Carry warm clothes.", "Emergency: 112"],
    },
}


def serialize_doc(doc):
    doc["_id"] = str(doc["_id"])
    return doc


def find_user_by_email(email):
    try:
        return db.users.find_one({"email": email})
    except PyMongoError:
        return next((user for user in memory_store["users"] if user["email"] == email), None)


def insert_memory(collection, doc):
    stored = {**doc, "_id": str(len(memory_store[collection]) + 1)}
    memory_store[collection].append(stored)
    return stored["_id"]


def insert_doc(collection, doc):
    try:
        result = db[collection].insert_one(doc)
        return result.inserted_id
    except PyMongoError:
        return insert_memory(collection, doc)


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    try:
        return db.users.find_one({"_id": ObjectId(user_id)})
    except (PyMongoError, ValueError, InvalidId):
        return next((user for user in memory_store["users"] if user["_id"] == user_id), None)


def build_trip(destination_name, budget, interests, days):
    destination = DESTINATIONS[destination_name]
    interests_set = {item.strip().lower() for item in interests}
    matching_places = [
        place for place in destination["places"]
        if place["type"].lower() in interests_set or any(tag in interests_set for tag in destination["tags"])
    ] or destination["places"]

    affordable_hotels = [hotel for hotel in destination["hotels"] if hotel["price"] <= max(budget * 0.35, 1500)]
    if not affordable_hotels:
        affordable_hotels = sorted(destination["hotels"], key=lambda hotel: hotel["price"])[:1]

    plan = []
    for day in range(1, days + 1):
        place = matching_places[(day - 1) % len(matching_places)]
        restaurant = destination["restaurants"][(day - 1) % len(destination["restaurants"])]
        plan.append({
            "day": day,
            "morning": f"Visit {place['name']} ({place['type']})",
            "afternoon": f"Lunch at {restaurant['name']} and local exploration",
            "evening": "Shopping, photography, or rest near hotel",
            "route": f"Hotel -> {place['name']} -> {restaurant['area']} -> Hotel",
            "time_schedule": "9:00 AM - 8:00 PM",
            "estimated_cost": place["cost"] + restaurant["avg_cost"],
        })

    return {
        "destination": destination_name,
        "places": matching_places,
        "hotels": affordable_hotels,
        "restaurants": destination["restaurants"],
        "day_plan": plan,
        "safety": destination["safety"],
        "alerts": ["Carry ID proof.", "Confirm booking before travel.", "Use GPS sharing with trusted contacts."],
    }


@app.route("/")
def index():
    return render_template("index.html", destinations=list(DESTINATIONS.keys()))


@app.get("/manifest.webmanifest")
def manifest():
    return send_from_directory("static", "manifest.webmanifest", mimetype="application/manifest+json")


@app.get("/service-worker.js")
def service_worker():
    return send_from_directory("static", "service-worker.js", mimetype="application/javascript")


@app.post("/api/signup")
def signup():
    data = request.json
    email = data["email"].lower()
    if find_user_by_email(email):
        return jsonify({"error": "Email already registered"}), 409

    user = {
        "name": data["name"],
        "email": email,
        "password": generate_password_hash(data["password"]),
        "location": data.get("location", ""),
        "preferences": data.get("preferences", []),
        "created_at": datetime.utcnow(),
    }
    user_id = insert_doc("users", user)
    session["user_id"] = str(user_id)
    return jsonify({"message": "Signup successful", "user": {"name": user["name"], "email": user["email"]}})


@app.post("/api/login")
def login():
    data = request.json
    user = find_user_by_email(data["email"].lower())
    if not user or not check_password_hash(user["password"], data["password"]):
        return jsonify({"error": "Invalid email or password"}), 401
    session["user_id"] = str(user["_id"])
    return jsonify({"message": "Login successful", "user": {"name": user["name"], "email": user["email"]}})


@app.get("/api/profile")
def profile():
    user = current_user()
    if not user:
        return jsonify({"error": "Not logged in"}), 401
    return jsonify({
        "name": user["name"],
        "email": user["email"],
        "location": user.get("location", ""),
        "preferences": user.get("preferences", []),
    })


@app.post("/api/recommend")
def recommend():
    data = request.json
    destination = data.get("destination")
    if destination not in DESTINATIONS:
        return jsonify({"error": "Please select a valid destination"}), 400

    budget = int(data.get("budget", 5000))
    days = max(1, min(int(data.get("days", 3)), 7))
    interests = data.get("interests", [])
    trip = build_trip(destination, budget, interests, days)

    insert_doc("trip_requests", {
        "user_id": session.get("user_id"),
        "destination": destination,
        "budget": budget,
        "days": days,
        "interests": interests,
        "trip": trip,
        "created_at": datetime.utcnow(),
    })
    return jsonify(trip)


@app.post("/api/book")
def book():
    data = request.json
    booking = {
        "user_id": session.get("user_id"),
        "type": data.get("type", "hotel"),
        "item_name": data["item_name"],
        "destination": data["destination"],
        "date": data.get("date", ""),
        "status": "Confirmed",
        "created_at": datetime.utcnow(),
    }
    booking_id = insert_doc("bookings", booking)
    return jsonify({"message": "Booking confirmed", "booking": serialize_doc({**booking, "_id": booking_id})})


@app.get("/api/notifications")
def notifications():
    alerts = [
        {"title": "Booking update", "message": "Your latest bookings will appear here instantly."},
        {"title": "Travel alert", "message": "Check weather and local guidance before starting your route."},
    ]
    return jsonify(alerts)


@app.post("/api/chat")
def chat():
    data = request.json
    message = data.get("message", "")
    destination = data.get("destination", "selected destination")
    api_key = os.getenv("GROK_API_KEY")

    if api_key:
        try:
            response = requests.post(
                "https://api.x.ai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": os.getenv("GROK_MODEL", "grok-3-latest"),
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a 24/7 travel support assistant for an Indian tourism planning app. Give short, practical help.",
                        },
                        {"role": "user", "content": message},
                    ],
                    "temperature": 0.4,
                },
                timeout=15,
            )
            response.raise_for_status()
            answer = response.json()["choices"][0]["message"]["content"]
            return jsonify({"answer": answer, "provider": "grok"})
        except requests.RequestException:
            pass

    fallback = (
        f"For {destination}, I can help with hotels, restaurants, routes, safety, bookings, and emergency support. "
        "Please share your issue, date, budget, or location. For urgent danger call 112 immediately."
    )
    return jsonify({"answer": fallback, "provider": "local-fallback"})


if __name__ == "__main__":
    app.run(debug=True)
