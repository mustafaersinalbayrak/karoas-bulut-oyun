from abc import ABC, abstractmethod
from enum import Enum
from app.modules.module_3.exceptions import (
    InsufficientMinutesError,
    InvalidSubscriptionDataError,
    InvalidSubscriptionStateError,
)


# Abonelik durumlarını temsil eden sabit enum sınıfı
class SubscriptionStatus(Enum):
    TRIAL = "trial"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"


# Tüm abonelik paketleri için temel soyut sınıf
class SubscriptionBase(ABC):
    _ALLOWED_TRANSITIONS = {
        SubscriptionStatus.TRIAL: {SubscriptionStatus.ACTIVE, SubscriptionStatus.CANCELLED},
        SubscriptionStatus.ACTIVE: {SubscriptionStatus.SUSPENDED, SubscriptionStatus.CANCELLED},
        SubscriptionStatus.SUSPENDED: {SubscriptionStatus.ACTIVE, SubscriptionStatus.CANCELLED},
        SubscriptionStatus.CANCELLED: set(),
    }

    # Yeni bir abonelik nesnesi başlatır ve temel alanları doğrular
    def __init__(
        self,
        subscription_id: str,
        player_id: str,
        monthly_fee: float,
        remaining_minutes: int,
        status: SubscriptionStatus = SubscriptionStatus.TRIAL,
    ) -> None:
        if not subscription_id or not subscription_id.strip():
            raise InvalidSubscriptionDataError("subscription_id", "boş olamaz")
        if not player_id or not player_id.strip():
            raise InvalidSubscriptionDataError("player_id", "boş olamaz")
        if not isinstance(status, SubscriptionStatus):
            raise InvalidSubscriptionDataError("status", "geçersiz abonelik durumu")

        self._subscription_id = subscription_id.strip()
        self._player_id = player_id.strip()
        self._status = status
        self.monthly_fee = monthly_fee
        self.remaining_minutes = remaining_minutes

    # Abonelik kimliğini döndürür
    @property
    def subscription_id(self) -> str:
        return self._subscription_id

    # Abonelik sahibi oyuncunun kimliğini döndürür
    @property
    def player_id(self) -> str:
        return self._player_id

    # Aylık taban abonelik ücretini döndürür
    @property
    def monthly_fee(self) -> float:
        return self._monthly_fee

    # Aylık taban abonelik ücretini doğrulayarak günceller
    @monthly_fee.setter
    def monthly_fee(self, value: float) -> None:
        if value < 0:
            raise InvalidSubscriptionDataError("monthly_fee", "negatif olamaz")
        self._monthly_fee = float(value)

    # Kullanılabilir kalan oyun dakikasını döndürür
    @property
    def remaining_minutes(self) -> int:
        return self._remaining_minutes

    # Kalan oyun dakikasını doğrulayarak günceller
    @remaining_minutes.setter
    def remaining_minutes(self, value: int) -> None:
        if value < 0:
            raise InvalidSubscriptionDataError("remaining_minutes", "negatif olamaz")
        self._remaining_minutes = int(value)

    # Aboneliğin güncel durumunu döndürür
    @property
    def status(self) -> SubscriptionStatus:
        return self._status

    # Abonelik durumunu yalnızca izin verilen geçiş kurallarına göre değiştirir
    def transition_status(self, new_status: SubscriptionStatus) -> None:
        if not isinstance(new_status, SubscriptionStatus):
            raise InvalidSubscriptionDataError("status", "geçersiz abonelik durumu")
        if new_status not in self._ALLOWED_TRANSITIONS[self._status]:
            raise InvalidSubscriptionStateError(self._status.value, new_status.value)
        self._status = new_status

    # Belirtilen dakika kadar oyun süresini kalan bakiyeden düşer
    def consume_minutes(self, minutes: int) -> int:
        if minutes <= 0:
            raise InvalidSubscriptionDataError("minutes", "pozitif olmalıdır")
        if self._status not in {SubscriptionStatus.TRIAL, SubscriptionStatus.ACTIVE}:
            raise InvalidSubscriptionStateError(self._status.value, "kullanım")
        if minutes > self._remaining_minutes:
            raise InsufficientMinutesError(self._remaining_minutes, minutes)
        self._remaining_minutes -= minutes
        return self._remaining_minutes

    # Mevcut bakiyeye ek oyun dakikası tanımlar
    def add_minutes(self, minutes: int) -> int:
        if minutes <= 0:
            raise InvalidSubscriptionDataError("minutes", "pozitif olmalıdır")
        if self._status == SubscriptionStatus.CANCELLED:
            raise InvalidSubscriptionStateError(self._status.value, "dakika ekleme")
        self._remaining_minutes += minutes
        return self._remaining_minutes

    # Sözlük verisinden abonelik nesnesi üretmek için fabrika sınıf metodu
    @classmethod
    def from_dict(cls, data: dict) -> "SubscriptionBase":
        status_raw = data.get("status", SubscriptionStatus.TRIAL.value)
        status = status_raw if isinstance(status_raw, SubscriptionStatus) else SubscriptionStatus(status_raw)
        return cls(
            subscription_id=data["subscription_id"],
            player_id=data["player_id"],
            monthly_fee=data["monthly_fee"],
            remaining_minutes=data["remaining_minutes"],
            status=status,
        )

    # Abonelik kimlik biçiminin geçerliliğini doğrulayan statik yardımcı metot
    @staticmethod
    def is_valid_subscription_id(subscription_id: str) -> bool:
        return isinstance(subscription_id, str) and len(subscription_id.strip()) >= 4

    # Pakete göre indirim veya ek ücret dahil net aylık tutarı hesaplar
    @abstractmethod
    def calculate_effective_fee(self) -> float:
        pass

    # Abonelik paketinin sunduğu limit ve özellikleri sözlük olarak döndürür
    @abstractmethod
    def get_plan_limits(self) -> dict:
        pass