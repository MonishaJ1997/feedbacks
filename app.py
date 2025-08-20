from flask import Flask, request, jsonify
from flask_restful import Api, Resource
import re
from datetime import datetime

app = Flask(__name__)
api = Api(app)

# In-memory "DB"
feedback_store = {}
feedback_id_counter = 1

EMAIL_REGEX = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w{2,}$")

def validate_payload(payload):
    errors = {}
    if not payload.get("name"):
        errors["name"] = "Name is required."
    if not payload.get("email"):
        errors["email"] = "Email is required."
    elif not EMAIL_REGEX.match(payload["email"]):
        errors["email"] = "Invalid email format."
    if not payload.get("message"):
        errors["message"] = "Message is required."
    return errors

class FeedbackList(Resource):
    def get(self):
        email_filter = request.args.get("email")
        items = list(feedback_store.values())
        if email_filter:
            items = [f for f in items if f["email"].lower() == email_filter.lower()]
        return {"count": len(items), "data": items}, 200

    def post(self):
        global feedback_id_counter
        payload = request.get_json(silent=True) or {}
        errors = validate_payload(payload)
        if errors:
            return {"status": "error", "errors": errors}, 400

        item = {
            "id": feedback_id_counter,
            "name": payload["name"].strip(),
            "email": payload["email"].strip(),
            "message": payload["message"].strip(),
            "created_at": datetime.utcnow().isoformat() + "Z"
        }
        feedback_store[feedback_id_counter] = item
        feedback_id_counter += 1

        return {
            "status": "success",
            "message": f"Thank you, {item['name']}! Your feedback has been received.",
            "feedback": item
        }, 201

class FeedbackDetail(Resource):
    def get(self, feedback_id):
        item = feedback_store.get(feedback_id)
        if not item:
            return {"status": "error", "message": "Feedback not found."}, 404
        return item, 200

    def delete(self, feedback_id):
        item = feedback_store.pop(feedback_id, None)
        if not item:
            return {"status": "error", "message": "Feedback not found."}, 404
        return {"status": "success", "message": f"Feedback {feedback_id} deleted."}, 200

# Default route shows all feedback
@app.route("/", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "feedback-api",
        "default_feedback": list(feedback_store.values())
    }), 200

# Seed multiple default feedback entries
def seed_default():
    global feedback_id_counter
    default_feedbacks = [
        {"name": "Demo User", "email": "demo@example.com", "message": "Loving the product!"},
        {"name": "Alice Smith", "email": "alice@example.com", "message": "Great support!"},
        {"name": "Bob Johnson", "email": "bob@example.com", "message": "Easy to use API."}
    ]
    for fb in default_feedbacks:
        feedback_store[feedback_id_counter] = {
            "id": feedback_id_counter,
            **fb,
            "created_at": datetime.utcnow().isoformat() + "Z"
        }
        feedback_id_counter += 1

if __name__ == "__main__":
    seed_default()  # ensures multiple default feedback entries exist
    app.run(host="0.0.0.0", port=5000, debug=False)
