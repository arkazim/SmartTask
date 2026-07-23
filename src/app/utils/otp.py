import random


class OTPGenerator:
    """
    Generates numeric OTP codes. 
    """

    def __init__(self, length: int = 6):
        self._length = length

    def generate(self) -> str:
        return "".join(str(random.randint(0, 9)) for _ in range(self._length))