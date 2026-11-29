# Abonelik modulu icin temel istisna sinifi
class SubscriptionError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)


# Gecersiz abonelik alani veya negatif deger girildiginde firlatilir
class InvalidSubscriptionDataError(SubscriptionError):
    def __init__(self, field: str, reason: str) -> None:
        super().__init__(f"Gecersiz abonelik verisi ({field}): {reason}")


# Abonelik durumlari arasinda yasak gecis yapildiginda firlatilir
class InvalidSubscriptionStateError(SubscriptionError):
    def __init__(self, current_status: str, target_status: str) -> None:
        super().__init__(f"Durum gecisi gecersiz: {current_status} -> {target_status}")


# Kullanilmak istenen sure kalan sureden fazla oldugunda firlatilir
class InsufficientMinutesError(SubscriptionError):
    def __init__(self, remaining: int, requested: int) -> None:
        super().__init__(f"Yetersiz dakika: kalan {remaining}, istenen {requested}")


# Verilen ID veya oyuncuya ait abonelik bulunamadiginda firlatilir
class SubscriptionNotFoundError(SubscriptionError):
    def __init__(self, identifier: str) -> None:
        super().__init__(f"Abonelik bulunamadi: {identifier}")