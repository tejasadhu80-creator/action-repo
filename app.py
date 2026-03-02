from flask import Flask, request, jsonify, render_template
from pymongo import MongoClient
from datetime import datetime

app = Flask(__name__)

# MongoDB connection
client = MongoClient("mongodb://localhost:27017/")
db = client["github_events"]
collection = db["events"]

# -------------------------
# Webhook Endpoint
# -------------------------
@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    event_type = request.headers.get("X-GitHub-Event")

    if event_type == "push":
        author = data["pusher"]["name"]
        to_branch = data["ref"].split("/")[-1]
        timestamp = data["head_commit"]["timestamp"]

        collection.insert_one({
            "action_type": "push",
            "author": author,
            "from_branch": None,
            "to_branch": to_branch,
            "timestamp": timestamp
        })

    elif event_type == "pull_request":
        action = data["action"]
        pr = data["pull_request"]

        author = pr["user"]["login"]
        from_branch = pr["head"]["ref"]
        to_branch = pr["base"]["ref"]

        # PR Created
        if action == "opened":
            collection.insert_one({
                "action_type": "pull_request",
                "author": author,
                "from_branch": from_branch,
                "to_branch": to_branch,
                "timestamp": pr["created_at"]
            })

        # PR Merged
        if action == "closed" and pr["merged"]:
            collection.insert_one({
                "action_type": "merge",
                "author": author,
                "from_branch": from_branch,
                "to_branch": to_branch,
                "timestamp": pr["merged_at"]
            })

    return jsonify({"status": "success"}), 200


# -------------------------
# Fetch Events for UI
# -------------------------
@app.route("/events", methods=["GET"])
def get_events():
    events = list(collection.find().sort("timestamp", -1).limit(20))

    for event in events:
        event["_id"] = str(event["_id"])

    return jsonify(events)


@app.route("/")
def home():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)