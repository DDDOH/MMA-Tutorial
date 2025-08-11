# Python Colloquium 2025 – Tutorial 1
# Exercise 2: OOP + File & DB Integration (Updated with from_dict)

import json
import sqlite3
import os
from sqlite_example import print_table

# === 🧱 Part A: Class Definitions ===

class Property:
    def __init__(self, property_id, location, type_, price_per_night, features, tags):
        self.property_id = property_id
        self.location = location
        self.type = type_
        self.price_per_night = price_per_night
        self.features = features
        self.tags = tags

    def to_dict(self):
        return {
            "property_id": self.property_id,
            "location": self.location,
            "type": self.type,  # keep JSON field as "type"
            "price_per_night": self.price_per_night,
            "features": self.features,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, d):
        """ 
        A class method is a method that is bound to the class, not a specific instance.
        It is defined with the @classmethod decorator and takes 'cls' as its first parameter,
        which refers to the class itself (similar to how 'self' refers to an instance).
        
        Common uses:
        - Working with or modifying class-level data
        - Providing alternate constructors (different ways to create objects)
        
        Here, 'from_dict' is a class method that acts as an alternate constructor.
        It takes a dictionary (such as one loaded from JSON) and returns a new Property object.
        In our case, it also maps the JSON key 'type' to the constructor parameter 'type_'
        because 'type' is a reserved keyword in Python.
        """
        return cls(
            property_id=d["property_id"],
            location=d["location"],
            type_=d["type"],  # map "type" key to type_ param
            price_per_night=d["price_per_night"],
            features=d["features"],
            tags=d["tags"]
        )


class User:
    def __init__(self, user_id, name, group_size, preferred_environment, budget):
        self.user_id = user_id
        self.name = name
        self.group_size = group_size
        self.preferred_environment = preferred_environment
        self.budget = budget

    def matches(self, property_obj):
        """Returns True if property is within budget and preferred environment."""
        return (
            property_obj.price_per_night <= self.budget and
            self.preferred_environment in property_obj.tags
        )

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "name": self.name,
            "group_size": self.group_size,
            "preferred_environment": self.preferred_environment,
            "budget": self.budget,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            user_id=d["user_id"],
            name=d["name"],
            group_size=d["group_size"],
            preferred_environment=d["preferred_environment"],
            budget=d["budget"]
        )


# === Sample Data ===

properties = [
    Property(1, "Banff", "cabin", 180, ["hot tub", "fireplace"], ["mountain", "remote"]),
    Property(2, "Tofino", "house", 120, ["ocean view", "pet friendly"], ["beach"]),
    Property(3, "Toronto", "apartment", 110, ["city view", "wifi"], ["urban"]),
]

users = [
    User(1, "Alice", 2, "mountain", 200),
    User(2, "Bob", 4, "beach", 140),
]

# === 💾 Part B: JSON File I/O ===

# Save data to JSON
with open("properties.json", "w") as f:
    json.dump([p.to_dict() for p in properties], f, indent=2)

with open("users.json", "w") as f:
    json.dump([u.to_dict() for u in users], f, indent=2)

# Load and reconstruct using from_dict
with open("properties.json", "r") as f:
    loaded_props = [Property.from_dict(p) for p in json.load(f)]

with open("users.json", "r") as f:
    loaded_users = [User.from_dict(u) for u in json.load(f)]

# Test matching logic
print("\nMatching Results:")
for user in loaded_users:
    for prop in loaded_props:
        if user.matches(prop):
            print(f"{user.name} matches with {prop.type} in {prop.location} (${prop.price_per_night}/night)")

# === 🗄️ Part C: SQLite Integration ===

db_file = "rentals.db"

# If the database file already exists, delete it (this removes all tables & data)
if os.path.exists(db_file):
    os.remove(db_file)
    print("Database reset: old file deleted.")

# Create SQLite DB
conn = sqlite3.connect("rentals.db")
cur = conn.cursor()

# Create tables
cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    group_size INTEGER,
    preferred_environment TEXT,
    budget REAL
)
""")
# Commit any pending changes so schema is updated
conn.commit()
# Check all tables in the database
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cur.fetchall()
print("Tables in database:", tables)



cur.execute("""
CREATE TABLE IF NOT EXISTS properties (
    property_id INTEGER PRIMARY KEY,
    location TEXT,
    type TEXT,
    price_per_night REAL,
    features TEXT,
    tags TEXT
)
""")
# Commit any pending changes so schema is updated
conn.commit()
# Check all tables in the database
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cur.fetchall()
print("Tables in database:", tables)





# Insert sample data
for u in users:
    cur.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?)", (
        u.user_id, u.name, u.group_size, u.preferred_environment, u.budget
    ))
print_table(cur, "Users table after initial inserts:", table_name="users")

for p in properties:
    cur.execute("INSERT INTO properties VALUES (?, ?, ?, ?, ?, ?)", (
        p.property_id, p.location, p.type, p.price_per_night,
        ",".join(p.features), ",".join(p.tags)
    ))
print_table(cur, "Properties table after initial inserts:", table_name="properties")





# Query: all properties under a given user's budget
target_user_id = 2  # e.g., Bob
cur.execute("SELECT budget FROM users WHERE user_id = ?", (target_user_id,))
budget = cur.fetchone()[0]

print(f"\nProperties under user {target_user_id}'s budget (${budget}):")
cur.execute("SELECT location, type, price_per_night FROM properties WHERE price_per_night <= ?", (budget,))
for row in cur.fetchall():
    print(f"{row[1].title()} in {row[0]}: ${row[2]}/night")

conn.close()