from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.models import User, Transaction

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/api/admin/transactions", methods=["GET"])
@jwt_required()
def get_all_transactions():
    user_id = get_jwt_identity()

    current_user = User.query.get(user_id)

    if not current_user:
        return jsonify({"message": "User not found"}), 404

    if current_user.role != "admin":
        return jsonify({"message": "Admin access required"}), 403

    transactions = Transaction.query.order_by(Transaction.id.desc()).all()

    result = []

    for trx in transactions:
        result.append({
            "id": trx.id,
            "user_id": trx.user_id,
            "type": trx.type,
            "merchant_name": trx.merchant_name,
            "amount": float(trx.amount),
            "currency": trx.currency,
            "description": trx.description,
            "status": trx.status,
            "idempotency_key": trx.idempotency_key,
            "related_transaction_id": trx.related_transaction_id
        })

    return jsonify(result), 200