"""Email OTP generation and verification script.

Verified invariants:
- OTP format: generating 6 characters from decimal digits 0-9 using
  ``math.floor(random.random() * 10)`` for ``random.random()`` in ``[0.0, 1.0)``
  always yields a 6-character ASCII digit string ``OTP`` (length 6, every char
  in ``0..9``).
- Message shape: ``msg`` is always ``f"{OTP} is your OTP"`` (length 18) and is
  sent to the entered email over TLS SMTP without mutating ``digits`` or the
  entered email string.
- Verification soundness: candidate input ``a`` prints ``"Verified"`` if and
  only if ``a == OTP``; any mismatch (smallest failing example: ``""`` against
  ``"000000"``) prints ``"Please Check your OTP again"``.
"""

import os
import math
import random
import smtplib

digits="0123456789"
OTP=""
for i in range(6):
    OTP+=digits[math.floor(random.random()*10)]
otp = OTP + " is your OTP"
msg= otp
s = smtplib.SMTP('smtp.gmail.com', 587)
s.starttls()
s.login("Your Gmail Account", "You app password")
emailid = input("Enter your email: ")
s.sendmail('&&&&&&&&&&&',emailid,msg)
a = input("Enter Your OTP >>: ")
if a == OTP:
    print("Verified")
else:
    print("Please Check your OTP again")