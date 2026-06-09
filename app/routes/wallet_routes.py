from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import Wallet, Transaction

wallet_bp = Blueprint("wallet", __name__)


@wallet_bp.route("/api/wallet", methods=["GET"])
@jwt_required()
def get_wallet():
    
    user_id = get_jwt_identity()

    wallet = Wallet.query.filter_by(user_id=user_id).first()

    if not wallet:
        return jsonify({"message": "Wallet not found"}), 404

    return jsonify({
        "balance": float(wallet.balance),
        "currency": wallet.currency
    }), 200


@wallet_bp.route("/api/wallet/topup", methods=["POST"])
@jwt_required()
def topup_wallet():
    
    user_id = get_jwt_identity()
    data = request.get_json()

    amount = data.get("amount")

    if amount is None:
        return jsonify({"message": "Amount is required"}), 400

    if amount <= 0:
        return jsonify({"message": "Amount must be greater than 0"}), 400

    wallet = Wallet.query.filter_by(user_id=user_id).first()

    if not wallet:
        return jsonify({"message": "Wallet not found"}), 404

    wallet.balance = wallet.balance + amount
    
    transaction = Transaction(
    user_id=user_id,
    type="TOPUP",
    amount=amount,
    currency=wallet.currency,
    description="Wallet top up",
    status="SUCCESS"
)

    db.session.add(transaction)   
    db.session.commit()

    return jsonify({
        "message": "Top up successful",
        "balance": float(wallet.balance),
        "currency": wallet.currency
    }), 200