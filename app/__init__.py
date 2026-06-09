from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flasgger import Swagger

db = SQLAlchemy()
jwt = JWTManager()


def create_app():
    app = Flask(__name__)

    app.config.from_object("app.config.Config")

    db.init_app(app)
    jwt.init_app(app)
    Swagger(app)

    from app.routes.auth_routes import auth_bp
    from app.routes.wallet_routes import wallet_bp
    from app.routes.payment_routes import payment_bp
    from app.routes.admin_routes import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(wallet_bp)
    app.register_blueprint(payment_bp)
    app.register_blueprint(admin_bp)

    return app