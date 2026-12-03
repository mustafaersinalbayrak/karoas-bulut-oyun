from app.modules.module_3.base import SubscriptionBase, SubscriptionStatus
from app.modules.module_3.exceptions import (
    InvalidSubscriptionDataError,
    InvalidSubscriptionStateError,
)


# Standart çözünürlük ve reklam destekli seçenek sunan temel abonelik sınıfı
class BasicSubscription(SubscriptionBase):
    _VALID_RESOLUTIONS = {"720p", "1080p"}
    _VALID_FPS = {30, 60}

    # Temel abonelik nesnesini paket parametreleriyle başlatır
    def __init__(
        self,
        subscription_id: str,
        player_id: str,
        monthly_fee: float = 149.90,
        remaining_minutes: int = 600,
        status: SubscriptionStatus = SubscriptionStatus.TRIAL,
        max_resolution: str = "1080p",
        max_fps: int = 60,
        ad_supported: bool = True,
        student_discount_rate: float = 0.0,
        max_session_minutes: int = 180,
    ) -> None:
        super().__init__(subscription_id, player_id, monthly_fee, remaining_minutes, status)
        if max_resolution not in self._VALID_RESOLUTIONS:
            raise InvalidSubscriptionDataError("max_resolution", "temel paket için 720p veya 1080p olmalıdır")
        if max_fps not in self._VALID_FPS:
            raise InvalidSubscriptionDataError("max_fps", "temel paket için 30 veya 60 olmalıdır")
        if max_session_minutes < 30 or max_session_minutes > 360:
            raise InvalidSubscriptionDataError("max_session_minutes", "30 ile 360 dakika arasında olmalıdır")

        self._max_resolution = max_resolution
        self._max_fps = max_fps
        self._ad_supported = bool(ad_supported)
        self._max_session_minutes = int(max_session_minutes)
        self.student_discount_rate = student_discount_rate

    # Desteklenen azami ekran çözünürlüğünü döndürür
    @property
    def max_resolution(self) -> str:
        return self._max_resolution

    # Desteklenen azami kare hızını döndürür
    @property
    def max_fps(self) -> int:
        return self._max_fps

    # Reklam destekli indirim durumunu döndürür
    @property
    def ad_supported(self) -> bool:
        return self._ad_supported

    # Tek oturumda izin verilen azami oyun süresini döndürür
    @property
    def max_session_minutes(self) -> int:
        return self._max_session_minutes

    # Öğrenci indirim oranını döndürür
    @property
    def student_discount_rate(self) -> float:
        return self._student_discount_rate

    # Öğrenci indirim oranını sınır kontrolleriyle günceller
    @student_discount_rate.setter
    def student_discount_rate(self, value: float) -> None:
        if value < 0.0 or value > 0.50:
            raise InvalidSubscriptionDataError("student_discount_rate", "0.0 ile 0.50 arasında olmalıdır")
        self._student_discount_rate = float(value)

    # Reklam desteği ve öğrenci indirimini uygulayarak net aylık ücreti hesaplar
    def calculate_effective_fee(self) -> float:
        fee = self.monthly_fee
        if self._ad_supported:
            fee *= 0.85
        fee *= 1.0 - self._student_discount_rate
        return round(fee, 2)

    # Temel abonelik paketinin teknik sınırlarını sözlük olarak döndürür
    def get_plan_limits(self) -> dict:
        return {
            "plan_type": "basic",
            "max_resolution": self._max_resolution,
            "max_fps": self._max_fps,
            "max_session_minutes": self._max_session_minutes,
            "queue_priority": "standard",
            "ray_tracing": False,
            "ad_supported": self._ad_supported,
            "effective_fee": self.calculate_effective_fee(),
        }

    # Hafta sonu kampanyası kapsamında ek oyun dakikası tanımlar
    def apply_weekend_bonus(self, bonus_minutes: int = 60) -> int:
        if bonus_minutes <= 0 or bonus_minutes > 120:
            raise InvalidSubscriptionDataError("bonus_minutes", "1 ile 120 dakika arasında olmalıdır")
        if self.status not in {SubscriptionStatus.TRIAL, SubscriptionStatus.ACTIVE}:
            raise InvalidSubscriptionStateError(self.status.value, "hafta sonu bonusu")
        return self.add_minutes(bonus_minutes)

    # İstenen oturum süresinin temel paket kurallarına uygunluğunu denetler
    def can_start_session(self, requested_minutes: int) -> bool:
        if self.status not in {SubscriptionStatus.TRIAL, SubscriptionStatus.ACTIVE}:
            return False
        if requested_minutes <= 0 or requested_minutes > self._max_session_minutes:
            return False
        return requested_minutes <= self.remaining_minutes

    # Temel abonelik nesnesini serileştirilebilir sözlüğe dönüştürür
    def to_dict(self) -> dict:
        return {
            "plan_type": "basic",
            "subscription_id": self.subscription_id,
            "player_id": self.player_id,
            "monthly_fee": self.monthly_fee,
            "remaining_minutes": self.remaining_minutes,
            "status": self.status.value,
            "max_resolution": self._max_resolution,
            "max_fps": self._max_fps,
            "ad_supported": self._ad_supported,
            "student_discount_rate": self._student_discount_rate,
            "max_session_minutes": self._max_session_minutes,
        }

    # Sözlük verisinden temel abonelik nesnesi oluşturur
    @classmethod
    def from_dict(cls, data: dict) -> "BasicSubscription":
        status_raw = data.get("status", SubscriptionStatus.TRIAL.value)
        status = status_raw if isinstance(status_raw, SubscriptionStatus) else SubscriptionStatus(status_raw)
        return cls(
            subscription_id=data["subscription_id"],
            player_id=data["player_id"],
            monthly_fee=data.get("monthly_fee", 149.90),
            remaining_minutes=data.get("remaining_minutes", 600),
            status=status,
            max_resolution=data.get("max_resolution", "1080p"),
            max_fps=data.get("max_fps", 60),
            ad_supported=data.get("ad_supported", True),
            student_discount_rate=data.get("student_discount_rate", 0.0),
            max_session_minutes=data.get("max_session_minutes", 180),
        )


# Yüksek çözünürlük, ışın izleme ve öncelikli sunucu erişimi sunan üst düzey abonelik sınıfı
class PremiumSubscription(SubscriptionBase):
    _VALID_RESOLUTIONS = {"1440p", "4K"}
    _VALID_FPS = {60, 120, 240}

    # Premium abonelik nesnesini donanım ve sadakat özellikleriyle başlatır
    def __init__(
        self,
        subscription_id: str,
        player_id: str,
        monthly_fee: float = 349.90,
        remaining_minutes: int = 2400,
        status: SubscriptionStatus = SubscriptionStatus.ACTIVE,
        max_resolution: str = "4K",
        max_fps: int = 120,
        ray_tracing_enabled: bool = True,
        priority_level: int = 1,
        loyalty_months: int = 0,
        cloud_storage_gb: int = 100,
    ) -> None:
        super().__init__(subscription_id, player_id, monthly_fee, remaining_minutes, status)
        if max_resolution not in self._VALID_RESOLUTIONS:
            raise InvalidSubscriptionDataError("max_resolution", "premium paket için 1440p veya 4K olmalıdır")
        if max_fps not in self._VALID_FPS:
            raise InvalidSubscriptionDataError("max_fps", "premium paket için 60, 120 veya 240 olmalıdır")

        self._max_resolution = max_resolution
        self._max_fps = max_fps
        self._ray_tracing_enabled = bool(ray_tracing_enabled)
        self.priority_level = priority_level
        self.loyalty_months = loyalty_months
        self.cloud_storage_gb = cloud_storage_gb

    # Desteklenen azami ekran çözünürlüğünü döndürür
    @property
    def max_resolution(self) -> str:
        return self._max_resolution

    # Desteklenen azami kare hızını döndürür
    @property
    def max_fps(self) -> int:
        return self._max_fps

    # Işın izleme desteğinin açık olup olmadığını döndürür
    @property
    def ray_tracing_enabled(self) -> bool:
        return self._ray_tracing_enabled

    # Sunucu sıra öncelik seviyesini döndürür
    @property
    def priority_level(self) -> int:
        return self._priority_level

    # Sunucu sıra öncelik seviyesini doğrulayarak günceller
    @priority_level.setter
    def priority_level(self, value: int) -> None:
        if value not in {1, 2, 3}:
            raise InvalidSubscriptionDataError("priority_level", "1, 2 veya 3 olmalıdır")
        self._priority_level = int(value)

    # Kesintisiz abonelik ay sayısını döndürür
    @property
    def loyalty_months(self) -> int:
        return self._loyalty_months

    # Sadakat süresini negatif olmayacak şekilde günceller
    @loyalty_months.setter
    def loyalty_months(self, value: int) -> None:
        if value < 0:
            raise InvalidSubscriptionDataError("loyalty_months", "negatif olamaz")
        self._loyalty_months = int(value)

    # Bulut kayıt alanı kapasitesini GB cinsinden döndürür
    @property
    def cloud_storage_gb(self) -> int:
        return self._cloud_storage_gb

    # Bulut kayıt alanı kapasitesini sınır kontrolleriyle günceller
    @cloud_storage_gb.setter
    def cloud_storage_gb(self, value: int) -> None:
        if value < 50 or value > 2000:
            raise InvalidSubscriptionDataError("cloud_storage_gb", "50 ile 2000 GB arasında olmalıdır")
        self._cloud_storage_gb = int(value)

    # Sadakat indirimi ve en yüksek öncelik ek ücretini hesaplayarak net tutarı döndürür
    def calculate_effective_fee(self) -> float:
        discount_rate = min(self._loyalty_months * 0.02, 0.20)
        fee = self.monthly_fee * (1.0 - discount_rate)
        if self._priority_level == 1:
            fee += 25.0
        return round(fee, 2)

    # Premium abonelik paketinin teknik sınırlarını sözlük olarak döndürür
    def get_plan_limits(self) -> dict:
        return {
            "plan_type": "premium",
            "max_resolution": self._max_resolution,
            "max_fps": self._max_fps,
            "queue_priority": f"tier_{self._priority_level}",
            "ray_tracing": self._ray_tracing_enabled,
            "cloud_storage_gb": self._cloud_storage_gb,
            "loyalty_months": self._loyalty_months,
            "effective_fee": self.calculate_effective_fee(),
        }

    # Dönem sonunda kullanılmayan dakikaların bir sonraki aya devredilecek miktarını hesaplar
    def calculate_rollover_minutes(self, max_rollover: int = 600) -> int:
        if max_rollover < 0:
            raise InvalidSubscriptionDataError("max_rollover", "negatif olamaz")
        if self.status != SubscriptionStatus.ACTIVE:
            return 0
        return min(self.remaining_minutes, max_rollover)

    # Bulut kayıt alanı kotasını 50 GB katları halinde artırır
    def upgrade_cloud_storage(self, extra_gb: int) -> int:
        if extra_gb <= 0 or extra_gb % 50 != 0:
            raise InvalidSubscriptionDataError("extra_gb", "50 GB ve katları olmalıdır")
        self.cloud_storage_gb = self._cloud_storage_gb + extra_gb
        return self._cloud_storage_gb

    # Premium abonelik nesnesini serileştirilebilir sözlüğe dönüştürür
    def to_dict(self) -> dict:
        return {
            "plan_type": "premium",
            "subscription_id": self.subscription_id,
            "player_id": self.player_id,
            "monthly_fee": self.monthly_fee,
            "remaining_minutes": self.remaining_minutes,
            "status": self.status.value,
            "max_resolution": self._max_resolution,
            "max_fps": self._max_fps,
            "ray_tracing_enabled": self._ray_tracing_enabled,
            "priority_level": self._priority_level,
            "loyalty_months": self._loyalty_months,
            "cloud_storage_gb": self._cloud_storage_gb,
        }

    # Sözlük verisinden premium abonelik nesnesi oluşturur
    @classmethod
    def from_dict(cls, data: dict) -> "PremiumSubscription":
        status_raw = data.get("status", SubscriptionStatus.ACTIVE.value)
        status = status_raw if isinstance(status_raw, SubscriptionStatus) else SubscriptionStatus(status_raw)
        return cls(
            subscription_id=data["subscription_id"],
            player_id=data["player_id"],
            monthly_fee=data.get("monthly_fee", 349.90),
            remaining_minutes=data.get("remaining_minutes", 2400),
            status=status,
            max_resolution=data.get("max_resolution", "4K"),
            max_fps=data.get("max_fps", 120),
            ray_tracing_enabled=data.get("ray_tracing_enabled", True),
            priority_level=data.get("priority_level", 1),
            loyalty_months=data.get("loyalty_months", 0),
            cloud_storage_gb=data.get("cloud_storage_gb", 100),
        )


# Birden fazla oyuncunun ortak dakika havuzunu paylaştığı aile aboneliği sınıfı
class FamilySubscription(SubscriptionBase):
    # Aile aboneliği nesnesini üye kapasitesi ve kişi başı kota kurallarıyla başlatır
    def __init__(
        self,
        subscription_id: str,
        player_id: str,
        monthly_fee: float = 449.90,
        remaining_minutes: int = 3600,
        status: SubscriptionStatus = SubscriptionStatus.ACTIVE,
        max_members: int = 4,
        per_member_minute_limit: int = 900,
        member_ids: list[str] | None = None,
        max_resolution: str = "1440p",
        max_fps: int = 120,
    ) -> None:
        super().__init__(subscription_id, player_id, monthly_fee, remaining_minutes, status)
        if max_members < 2 or max_members > 6:
            raise InvalidSubscriptionDataError("max_members", "2 ile 6 üye arasında olmalıdır")
        if max_resolution not in {"1080p", "1440p", "4K"}:
            raise InvalidSubscriptionDataError("max_resolution", "1080p, 1440p veya 4K olmalıdır")
        if max_fps not in {60, 120}:
            raise InvalidSubscriptionDataError("max_fps", "60 veya 120 olmalıdır")

        self._max_members = int(max_members)
        self._max_resolution = max_resolution
        self._max_fps = int(max_fps)
        self._member_ids: list[str] = []
        self._member_usage: dict[str, int] = {self.player_id: 0}
        self.per_member_minute_limit = per_member_minute_limit

        if member_ids:
            for member_id in member_ids:
                self.add_member(member_id)

    # Aile planına dahil edilebilecek azami kişi sayısını döndürür
    @property
    def max_members(self) -> int:
        return self._max_members

    # Yönetici hariç eklenmiş aile üyelerinin kimlik listesini döndürür
    @property
    def member_ids(self) -> list[str]:
        return list(self._member_ids)

    # Üye başına tanımlı aylık dakika sınırını döndürür
    @property
    def per_member_minute_limit(self) -> int:
        return self._per_member_minute_limit

    # Üye başına aylık dakika sınırını doğrulayarak günceller
    @per_member_minute_limit.setter
    def per_member_minute_limit(self, value: int) -> None:
        if value < 60:
            raise InvalidSubscriptionDataError("per_member_minute_limit", "en az 60 dakika olmalıdır")
        self._per_member_minute_limit = int(value)

    # Üyelerin dönem içi dakika tüketim dökümünü kopya olarak döndürür
    @property
    def member_usage(self) -> dict[str, int]:
        return dict(self._member_usage)

    # Aile havuzuna yeni bir alt üye ekler
    def add_member(self, member_id: str) -> list[str]:
        if self.status == SubscriptionStatus.CANCELLED:
            raise InvalidSubscriptionStateError(self.status.value, "üye ekleme")
        if not member_id or not member_id.strip():
            raise InvalidSubscriptionDataError("member_id", "boş olamaz")
        cleaned = member_id.strip()
        if cleaned == self.player_id or cleaned in self._member_ids:
            raise InvalidSubscriptionDataError("member_id", "bu oyuncu zaten aile planında kayıtlı")
        if len(self._member_ids) + 1 >= self._max_members:
            raise InvalidSubscriptionDataError("max_members", "aile üye kapasitesi dolu")

        self._member_ids.append(cleaned)
        self._member_usage[cleaned] = 0
        return list(self._member_ids)

    # Kayıtlı bir alt üyeyi aile havuzundan çıkarır
    def remove_member(self, member_id: str) -> list[str]:
        if member_id not in self._member_ids:
            raise InvalidSubscriptionDataError("member_id", "belirtilen üye aile planında bulunamadı")
        self._member_ids.remove(member_id)
        self._member_usage.pop(member_id, None)
        return list(self._member_ids)

    # Belirli bir aile üyesinin kendi kotası dahilinde ortak havuzdan süre kullanmasını sağlar
    def consume_member_minutes(self, member_id: str, minutes: int) -> int:
        if member_id != self.player_id and member_id not in self._member_ids:
            raise InvalidSubscriptionDataError("member_id", "oyuncu bu aile planına dahil değil")
        used_so_far = self._member_usage.get(member_id, 0)
        if used_so_far + minutes > self._per_member_minute_limit:
            raise InvalidSubscriptionDataError("per_member_minute_limit", "üye aylık kişisel kotasını aşıyor")
        remaining = self.consume_minutes(minutes)
        self._member_usage[member_id] = used_so_far + minutes
        return remaining

    # Yeni fatura döneminde tüm üyelerin kişisel kullanım sayaçlarını sıfırlar
    def reset_member_usage(self) -> None:
        self._member_usage = {self.player_id: 0}
        for member_id in self._member_ids:
            self._member_usage[member_id] = 0

    # Ek üye bedeli ve çoklu üye indirimini uygulayarak net aylık tutarı hesaplar
    def calculate_effective_fee(self) -> float:
        extra_members = len(self._member_ids)
        fee = self.monthly_fee + (extra_members * 35.0)
        if extra_members >= 2:
            fee *= 0.90
        return round(fee, 2)

    # Aile abonelik paketinin teknik sınırlarını ve üye kapasitesini döndürür
    def get_plan_limits(self) -> dict:
        return {
            "plan_type": "family",
            "max_resolution": self._max_resolution,
            "max_fps": self._max_fps,
            "max_members": self._max_members,
            "active_members": len(self._member_ids) + 1,
            "per_member_minute_limit": self._per_member_minute_limit,
            "effective_fee": self.calculate_effective_fee(),
        }

    # Aile aboneliği nesnesini serileştirilebilir sözlüğe dönüştürür
    def to_dict(self) -> dict:
        return {
            "plan_type": "family",
            "subscription_id": self.subscription_id,
            "player_id": self.player_id,
            "monthly_fee": self.monthly_fee,
            "remaining_minutes": self.remaining_minutes,
            "status": self.status.value,
            "max_members": self._max_members,
            "per_member_minute_limit": self._per_member_minute_limit,
            "member_ids": list(self._member_ids),
            "max_resolution": self._max_resolution,
            "max_fps": self._max_fps,
        }

    # Sözlük verisinden aile aboneliği nesnesi oluşturur
    @classmethod
    def from_dict(cls, data: dict) -> "FamilySubscription":
        status_raw = data.get("status", SubscriptionStatus.ACTIVE.value)
        status = status_raw if isinstance(status_raw, SubscriptionStatus) else SubscriptionStatus(status_raw)
        return cls(
            subscription_id=data["subscription_id"],
            player_id=data["player_id"],
            monthly_fee=data.get("monthly_fee", 449.90),
            remaining_minutes=data.get("remaining_minutes", 3600),
            status=status,
            max_members=data.get("max_members", 4),
            per_member_minute_limit=data.get("per_member_minute_limit", 900),
            member_ids=data.get("member_ids", []),
            max_resolution=data.get("max_resolution", "1440p"),
            max_fps=data.get("max_fps", 120),
        )