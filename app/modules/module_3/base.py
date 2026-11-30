from abc import ABC, abstractmethod
from enum import Enum
from app.modules.module_3.exceptions import InvalidSubscriptionDataError


# Abonelik durumlarını temsil eden sabit enum sınıfı
class SubscriptionStatus(Enum):
    TRIAL = "trial"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"


# Tüm abonelik paketleri için temel soyut sınıf
class SubscriptionBase(ABC):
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
        if monthly_fee < 0:
            raise InvalidSubscriptionDataError("monthly_fee", "negatif olamaz")
        if remaining_minutes < 0:
            raise InvalidSubscriptionDataError("remaining_minutes", "negatif olamaz")
        if not isinstance(status, SubscriptionStatus):
            raise InvalidSubscriptionDataError("status", "geçersiz abonelik durumu")

        self._subscription_id = subscription_id.strip()
        self._player_id = player_id.strip()
        self._monthly_fee = float(monthly_fee)
        self._remaining_minutes = int(remaining_minutes)
        self._status = status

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

    # Kullanılabilir kalan oyun dakikasını döndürür
    @property
    def remaining_minutes(self) -> int:
        return self._remaining_minutes

    # Aboneliğin güncel durumunu döndürür
    @property
    def status(self) -> SubscriptionStatus:
        return self._status

    # Pakete göre indirim veya ek ücret dahil net aylık tutarı hesaplar
    @abstractmethod
    def calculate_effective_fee(self) -> float:
        pass

    # Abonelik paketinin sunduğu limit ve özellikleri sözlük olarak döndürür
    @abstractmethod
    def get_plan_limits(self) -> dict:
        pass

    