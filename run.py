from flask import jsonify
from app import create_app

app = create_app()


@app.route("/")
def home():
    return jsonify({
        "message": "PayFlow API running"
    })


if __name__ == "__main__":
    app.run(debug=True)