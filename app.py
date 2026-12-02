import os

from flask import Flask, jsonify, request


def add(a, b):
    return a + b


def create_app():
    app = Flask(__name__)

    @app.get("/")
    def index():
        return jsonify(message=os.environ.get("MESSAGE", "Hello from ASOS demo"))

    @app.get("/health")
    def health():
        return jsonify(status="OK")

    @app.get("/add")
    def calculate():
        try:
            a = int(request.args["a"])
            b = int(request.args["b"])
        except (KeyError, ValueError):
            return jsonify(error="Provide integers a and b"), 400
        return jsonify(result=add(a, b))

    return app
