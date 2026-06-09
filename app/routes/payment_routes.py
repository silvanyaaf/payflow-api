from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models import Wallet, Transaction

payment_bp = Blueprint("payment", __name__)


@payment_bp.route("/api/payments", methods=["POST"])
@jwt_required()
def create_payment():
    user_id = get_jwt_identity()
    data = request.get_json()

    idempotency_key = request.headers.get("X-Idempotency-Key")

    if not idempotency_key:
        return jsonify({
            "message": "X-Idempotency-Key header is required"
        }), 400

    existing_transaction = Transaction.query.filter_by(
        user_id=user_id,
        idempotency_key=idempotency_key
    ).first()

    if existing_transaction:
        return jsonify({
            "message": "Duplicate request",
            "transaction_id": existing_transaction.id
        }), 409

    merchant_name = data.get("merchant_name")
    amount = data.get("amount")
    currency = data.get("currency", "IDR")
    description = data.get("description")

    if not merchant_name:
        return jsonify({"message": "merchant_name is required"}), 400

    if not amount or amount <= 0:
        return jsonify({"message": "amount must be greater than 0"}), 400

    wallet = Wallet.query.filter_by(user_id=user_id).first()

    if not wallet:
        return jsonify({"message": "Wallet not found"}), 404

    if wallet.balance < amount:
        return jsonify({"message": "Insufficient balance"}), 400

    wallet.balance -= amount

    transaction = Transaction(
        user_id=user_id,
        type="PAYMENT",
        merchant_name=merchant_name,
        amount=amount,
        currency=currency,
        description=description,
        status="SUCCESS",
        idempotency_key=idempotency_key
    )

    db.session.add(transaction)
    db.session.commit()

    return jsonify({
        "message": "Payment successful",
        "transaction_id": transaction.id,
        "remaining_balance": float(wallet.balance)
    }), 201


@payment_bp.route("/api/payments", methods=["GET"])
@jwt_required()
def get_payments():
    user_id = get_jwt_identity()

    transactions = Transaction.query.filter_by(
        user_id=user_id
    ).order_by(Transaction.id.desc()).all()

    result = []

    for trx in transactions:
        result.append({
            "id": trx.id,
            "type": trx.type,
            "merchant_name": trx.merchant_name,
            "amount": float(trx.amount),
            "currency": trx.currency,
            "description": trx.description,
            "status": trx.status,
            "idempotency_key": trx.idempotency_key
        })

    return jsonify(result), 200


@payment_bp.route("/api/payments/<int:payment_id>", methods=["GET"])
@jwt_required()
def get_payment_detail(payment_id):
    user_id = get_jwt_identity()

    transaction = Transaction.query.filter_by(
        id=payment_id,
        user_id=user_id
    ).first()

    if not transaction:
        return jsonify({"message": "Transaction not found"}), 404

    return jsonify({
        "id": transaction.id,
        "type": transaction.type,
        "merchant_name": transaction.merchant_name,
        "amount": float(transaction.amount),
        "currency": transaction.currency,
        "description": transaction.description,
        "status": transaction.status,
        "idempotency_key": transaction.idempotency_key,
        "related_transaction_id": transaction.related_transaction_id
    }), 200

@payment_bp.route("/api/payments/<int:payment_id>/refund", methods=["POST"])
@jwt_required()
def refund_payment(payment_id):
    user_id = get_jwt_identity()

    payment = Transaction.query.filter_by(
        id=payment_id,
        user_id=user_id,
        type="PAYMENT"
    ).first()

    if not payment:
        return jsonify({"message": "Payment transaction not found"}), 404

    if payment.status == "REFUNDED":
        return jsonify({"message": "Payment already refunded"}), 400

    if payment.status != "SUCCESS":
        return jsonify({"message": "Only successful payment can be refunded"}), 400

    wallet = Wallet.query.filter_by(user_id=user_id).first()

    if not wallet:
        return jsonify({"message": "Wallet not found"}), 404

    wallet.balance += payment.amount
    payment.status = "REFUNDED"

    refund_transaction = Transaction(
        user_id=user_id,
        type="REFUND",
        merchant_name=payment.merchant_name,
        amount=payment.amount,
        currency=payment.currency,
        description=f"Refund for payment #{payment.id}",
        status="SUCCESS",
        related_transaction_id=payment.id
    )

    db.session.add(refund_transaction)
    db.session.commit()

    return jsonify({
        "message": "Refund successful",
        "refund_transaction_id": refund_transaction.id,
        "refunded_payment_id": payment.id,
        "balance": float(wallet.balance)
    }), 200