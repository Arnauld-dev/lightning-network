from pydantic import BaseModel
from typing import Optional
from decimal import Decimal


class DRCToBurundiRequest(BaseModel):

    amount: Decimal
    recipient_number: str
    sender_number: str
    currency: str
    carrier: str

class OTPCodeValidationRequest(DRCToBurundiRequest):

    otp_code: int

class BurundiToDRCRequest(BaseModel):

    amount: Decimal
    recipient_number: str
    sender_number: str
    carrier: Optional[str] = 'Lumicash'

class BurundiToDRCOTPCodeValidation(BurundiToDRCRequest):

    otp_code: int 