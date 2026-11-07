from uuid import uuid4


class PaymentGateway:
    """Адаптер внешней платёжной системы.

    В учебной реализации эмулируется: карта, оканчивающаяся на 0000,
    считается картой без средств – платёж отклоняется.
    """

    def charge(self, card_number: str, amount: float) -> dict:
        if card_number.endswith("0000"):
            return {"success": False, "reason": "Недостаточно средств на карте"}
        return {"success": True, "transaction_id": f"TX-{uuid4().hex[:12].upper()}"}


def get_gateway() -> PaymentGateway:
    return PaymentGateway()
