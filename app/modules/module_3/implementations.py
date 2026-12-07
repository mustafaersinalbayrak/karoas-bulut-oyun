from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from app.modules.module_3.base import SubscriptionBase, SubscriptionStatus
from app.modules.module_3.exceptions import (
    InvalidSubscriptionDataError,
    InvalidSubscriptionStateError,
)

if TYPE_CHECKING:
    from app.modules.module_3.repository import SubscriptionRepository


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


# Abonelik yaşam döngüsü, paket geçişleri, promosyon ve faturalama iş kurallarını yöneten servis sınıfı
class SubscriptionService:
    # Depo örneği ve varsayılan kampanya kodlarıyla abonelik servisini başlatır
    def __init__(self, repository: SubscriptionRepository | None = None) -> None:
        if repository is None:
            from app.modules.module_3.repository import SubscriptionRepository as RepoClass

            repository = RepoClass()
        self._repository = repository
        self._promo_codes: dict[str, dict] = {
            "KAROAS10": {"discount_rate": 0.10, "bonus_minutes": 120},
            "OGRENCI20": {"discount_rate": 0.20, "bonus_minutes": 60},
            "HOSGELDIN15": {"discount_rate": 0.15, "bonus_minutes": 180},
        }
        self._redeemed_promos: set[tuple[str, str]] = set()
        self._audit_logs: list[dict] = []

    # Servisin bağlı olduğu abonelik deposunu döndürür
    @property
    def repository(self) -> SubscriptionRepository:
        return self._repository

    # Yeni bir temel abonelik oluşturur ve depoya kaydeder
    def create_basic_subscription(
        self,
        subscription_id: str,
        player_id: str,
        student_discount_rate: float = 0.0,
        ad_supported: bool = True,
        start_as_active: bool = False,
    ) -> BasicSubscription:
        self._validate_new_subscription_id(subscription_id)
        status = SubscriptionStatus.ACTIVE if start_as_active else SubscriptionStatus.TRIAL
        sub = BasicSubscription(
            subscription_id=subscription_id,
            player_id=player_id,
            status=status,
            ad_supported=ad_supported,
            student_discount_rate=student_discount_rate,
        )
        self._repository.add(sub)
        self._record_event("create_basic", sub.subscription_id, sub.player_id, sub.calculate_effective_fee())
        return sub

    # Yeni bir premium abonelik oluşturur ve depoya kaydeder
    def create_premium_subscription(
        self,
        subscription_id: str,
        player_id: str,
        max_resolution: str = "4K",
        max_fps: int = 120,
        priority_level: int = 1,
        loyalty_months: int = 0,
    ) -> PremiumSubscription:
        self._validate_new_subscription_id(subscription_id)
        sub = PremiumSubscription(
            subscription_id=subscription_id,
            player_id=player_id,
            max_resolution=max_resolution,
            max_fps=max_fps,
            priority_level=priority_level,
            loyalty_months=loyalty_months,
        )
        self._repository.add(sub)
        self._record_event("create_premium", sub.subscription_id, sub.player_id, sub.calculate_effective_fee())
        return sub

    # Yeni bir aile aboneliği oluşturur ve depoya kaydeder
    def create_family_subscription(
        self,
        subscription_id: str,
        player_id: str,
        max_members: int = 4,
        per_member_minute_limit: int = 900,
        member_ids: list[str] | None = None,
    ) -> FamilySubscription:
        self._validate_new_subscription_id(subscription_id)
        sub = FamilySubscription(
            subscription_id=subscription_id,
            player_id=player_id,
            max_members=max_members,
            per_member_minute_limit=per_member_minute_limit,
            member_ids=member_ids,
        )
        self._repository.add(sub)
        self._record_event("create_family", sub.subscription_id, sub.player_id, sub.calculate_effective_fee())
        return sub

    # Deneme veya askıdaki bir aboneliği aktif duruma geçirir
    def activate_subscription(self, subscription_id: str) -> SubscriptionBase:
        sub = self._repository.get_by_id(subscription_id)
        sub.transition_status(SubscriptionStatus.ACTIVE)
        self._repository.update(sub)
        self._record_event("activate", sub.subscription_id, sub.player_id, sub.calculate_effective_fee())
        return sub

    # Aktif bir aboneliği geçici olarak askıya alır
    def suspend_subscription(self, subscription_id: str, reason: str = "ödeme beklemede") -> SubscriptionBase:
        sub = self._repository.get_by_id(subscription_id)
        sub.transition_status(SubscriptionStatus.SUSPENDED)
        self._repository.update(sub)
        self._record_event("suspend", sub.subscription_id, sub.player_id, 0.0, note=reason)
        return sub

    # Aboneliği kalıcı olarak iptal eder
    def cancel_subscription(self, subscription_id: str, reason: str = "kullanıcı talebi") -> SubscriptionBase:
        sub = self._repository.get_by_id(subscription_id)
        sub.transition_status(SubscriptionStatus.CANCELLED)
        self._repository.update(sub)
        self._record_event("cancel", sub.subscription_id, sub.player_id, 0.0, note=reason)
        return sub

    # Oyuncunun talep edilen süre için bulut oyun oturumu başlatıp başlatamayacağını doğrular
    def authorize_player_session(self, player_id: str, requested_minutes: int) -> dict:
        if requested_minutes <= 0:
            raise InvalidSubscriptionDataError("requested_minutes", "pozitif olmalıdır")
        sub = self._repository.get_active_subscription_for_player(player_id)
        if sub is None:
            return {
                "authorized": False,
                "player_id": player_id,
                "reason": "oyuncu için aktif veya deneme aboneliği bulunamadı",
            }

        if isinstance(sub, BasicSubscription) and not sub.can_start_session(requested_minutes):
            return {
                "authorized": False,
                "player_id": player_id,
                "subscription_id": sub.subscription_id,
                "reason": "temel paket oturum veya bakiye sınırı aşıldı",
            }

        if isinstance(sub, FamilySubscription):
            used = sub.member_usage.get(player_id, 0)
            if used + requested_minutes > sub.per_member_minute_limit:
                return {
                    "authorized": False,
                    "player_id": player_id,
                    "subscription_id": sub.subscription_id,
                    "reason": "aile üyesi aylık kişisel dakika kotasını aşıyor",
                }

        if sub.remaining_minutes < requested_minutes:
            return {
                "authorized": False,
                "player_id": player_id,
                "subscription_id": sub.subscription_id,
                "reason": "yetersiz kalan oyun dakikası",
            }

        return {
            "authorized": True,
            "player_id": player_id,
            "subscription_id": sub.subscription_id,
            "remaining_minutes": sub.remaining_minutes,
            "limits": sub.get_plan_limits(),
        }

    # Tamamlanan oyun oturumunun süresini ilgili abonelik bakiyesinden düşer
    def record_session_usage(self, subscription_id: str, player_id: str, used_minutes: int) -> dict:
        sub = self._repository.get_by_id(subscription_id)
        if isinstance(sub, FamilySubscription):
            remaining = sub.consume_member_minutes(player_id, used_minutes)
        else:
            if sub.player_id != player_id:
                raise InvalidSubscriptionDataError("player_id", "bu abonelik belirtilen oyuncuya ait değil")
            remaining = sub.consume_minutes(used_minutes)

        self._repository.update(sub)
        self._record_event("consume_minutes", sub.subscription_id, player_id, 0.0, note=f"{used_minutes} dk")
        return {
            "subscription_id": sub.subscription_id,
            "player_id": player_id,
            "used_minutes": used_minutes,
            "remaining_minutes": remaining,
            "low_balance_warning": remaining <= 120,
        }

    # Aboneliğe ek dakika paketi yükler ve tutarı fatura kaydına işler
    def top_up_minutes(self, subscription_id: str, extra_minutes: int, unit_price_per_hour: float = 18.0) -> dict:
        if extra_minutes < 30 or extra_minutes % 30 != 0:
            raise InvalidSubscriptionDataError("extra_minutes", "30 dakika ve katları olmalıdır")
        if unit_price_per_hour < 0:
            raise InvalidSubscriptionDataError("unit_price_per_hour", "negatif olamaz")

        sub = self._repository.get_by_id(subscription_id)
        updated_minutes = sub.add_minutes(extra_minutes)
        charge = round((extra_minutes / 60.0) * unit_price_per_hour, 2)
        self._repository.update(sub)
        self._record_event("top_up_minutes", sub.subscription_id, sub.player_id, charge, note=f"+{extra_minutes} dk")
        return {
            "subscription_id": sub.subscription_id,
            "added_minutes": extra_minutes,
            "remaining_minutes": updated_minutes,
            "charged_amount": charge,
        }

    # Mevcut bir aboneliği kıstelyevm bakiye mahsubuyla Premium pakete yükseltir
    def upgrade_to_premium(
        self,
        subscription_id: str,
        max_resolution: str = "4K",
        max_fps: int = 120,
        priority_level: int = 1,
    ) -> dict:
        current = self._repository.get_by_id(subscription_id)
        if current.status == SubscriptionStatus.CANCELLED:
            raise InvalidSubscriptionStateError(current.status.value, "premium yükseltme")
        if isinstance(current, PremiumSubscription):
            raise InvalidSubscriptionDataError("plan_type", "abonelik zaten premium paketinde")

        prorated_credit = round(min(current.remaining_minutes * 0.08, current.calculate_effective_fee()), 2)
        carried_minutes = current.remaining_minutes + 2400
        upgraded = PremiumSubscription(
            subscription_id=current.subscription_id,
            player_id=current.player_id,
            remaining_minutes=carried_minutes,
            status=SubscriptionStatus.ACTIVE,
            max_resolution=max_resolution,
            max_fps=max_fps,
            priority_level=priority_level,
        )
        net_upgrade_charge = round(max(upgraded.calculate_effective_fee() - prorated_credit, 0.0), 2)
        self._repository.update(upgraded)
        self._record_event("upgrade_to_premium", upgraded.subscription_id, upgraded.player_id, net_upgrade_charge)
        return {
            "subscription_id": upgraded.subscription_id,
            "new_plan": "premium",
            "prorated_credit": prorated_credit,
            "net_upgrade_charge": net_upgrade_charge,
            "remaining_minutes": upgraded.remaining_minutes,
        }

    # Mevcut bir aboneliği ortak havuzlu Aile paketine dönüştürür
    def upgrade_to_family(
        self,
        subscription_id: str,
        max_members: int = 4,
        member_ids: list[str] | None = None,
    ) -> dict:
        current = self._repository.get_by_id(subscription_id)
        if current.status == SubscriptionStatus.CANCELLED:
            raise InvalidSubscriptionStateError(current.status.value, "aile paketi yükseltme")
        if isinstance(current, FamilySubscription):
            raise InvalidSubscriptionDataError("plan_type", "abonelik zaten aile paketinde")

        prorated_credit = round(min(current.remaining_minutes * 0.08, current.calculate_effective_fee()), 2)
        carried_minutes = current.remaining_minutes + 3600
        upgraded = FamilySubscription(
            subscription_id=current.subscription_id,
            player_id=current.player_id,
            remaining_minutes=carried_minutes,
            status=SubscriptionStatus.ACTIVE,
            max_members=max_members,
            member_ids=member_ids,
        )
        net_upgrade_charge = round(max(upgraded.calculate_effective_fee() - prorated_credit, 0.0), 2)
        self._repository.update(upgraded)
        self._record_event("upgrade_to_family", upgraded.subscription_id, upgraded.player_id, net_upgrade_charge)
        return {
            "subscription_id": upgraded.subscription_id,
            "new_plan": "family",
            "prorated_credit": prorated_credit,
            "net_upgrade_charge": net_upgrade_charge,
            "remaining_minutes": upgraded.remaining_minutes,
        }

    # Sisteme yeni bir promosyon kodu tanımlar
    def register_promo_code(self, code: str, discount_rate: float, bonus_minutes: int = 0) -> dict:
        if not code or not code.strip():
            raise InvalidSubscriptionDataError("code", "promosyon kodu boş olamaz")
        if discount_rate < 0.0 or discount_rate > 0.50:
            raise InvalidSubscriptionDataError("discount_rate", "0.0 ile 0.50 arasında olmalıdır")
        if bonus_minutes < 0:
            raise InvalidSubscriptionDataError("bonus_minutes", "negatif olamaz")

        normalized = code.strip().upper()
        self._promo_codes[normalized] = {
            "discount_rate": float(discount_rate),
            "bonus_minutes": int(bonus_minutes),
        }
        return {"code": normalized, **self._promo_codes[normalized]}

    # Geçerli bir promosyon kodunu aboneliğe uygular ve tekrar kullanımını engeller
    def apply_promo_code(self, subscription_id: str, code: str) -> dict:
        normalized = code.strip().upper() if isinstance(code, str) else ""
        if normalized not in self._promo_codes:
            raise InvalidSubscriptionDataError("code", f"geçersiz promosyon kodu: {code}")

        sub = self._repository.get_by_id(subscription_id)
        if sub.status == SubscriptionStatus.CANCELLED:
            raise InvalidSubscriptionStateError(sub.status.value, "promosyon uygulama")

        redemption_key = (sub.subscription_id, normalized)
        if redemption_key in self._redeemed_promos:
            raise InvalidSubscriptionDataError("code", "bu promosyon kodu bu abonelikte zaten kullanıldı")

        promo = self._promo_codes[normalized]
        sub.monthly_fee = round(sub.monthly_fee * (1.0 - promo["discount_rate"]), 2)
        if promo["bonus_minutes"] > 0:
            sub.add_minutes(promo["bonus_minutes"])

        self._redeemed_promos.add(redemption_key)
        self._repository.update(sub)
        self._record_event("apply_promo", sub.subscription_id, sub.player_id, 0.0, note=normalized)
        return {
            "subscription_id": sub.subscription_id,
            "applied_code": normalized,
            "new_effective_fee": sub.calculate_effective_fee(),
            "remaining_minutes": sub.remaining_minutes,
        }

    # Tek bir aboneliğin aylık fatura dönemini yeniler ve paket kotalarını tanımlar
    def renew_subscription_cycle(self, subscription_id: str) -> dict:
        sub = self._repository.get_by_id(subscription_id)
        if sub.status == SubscriptionStatus.TRIAL:
            sub.transition_status(SubscriptionStatus.ACTIVE)
        elif sub.status != SubscriptionStatus.ACTIVE:
            raise InvalidSubscriptionStateError(sub.status.value, "dönem yenileme")

        rollover_minutes = 0
        if isinstance(sub, PremiumSubscription):
            rollover_minutes = sub.calculate_rollover_minutes()
            sub.loyalty_months += 1
            sub.remaining_minutes = 2400 + rollover_minutes
        elif isinstance(sub, FamilySubscription):
            sub.add_minutes(3600)
            sub.reset_member_usage()
        else:
            sub.add_minutes(600)

        billed_amount = sub.calculate_effective_fee()
        self._repository.update(sub)
        self._record_event("renew_cycle", sub.subscription_id, sub.player_id, billed_amount)
        return {
            "subscription_id": sub.subscription_id,
            "status": sub.status.value,
            "billed_amount": billed_amount,
            "rollover_minutes": rollover_minutes,
            "remaining_minutes": sub.remaining_minutes,
        }

    # Depodaki tüm aktif ve deneme abonelikleri için toplu dönem yenileme çalıştırır
    def run_bulk_billing_cycle(self) -> dict:
        renewed_ids: list[str] = []
        total_collected = 0.0
        for sub in self._repository.get_all():
            if sub.status in {SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIAL}:
                result = self.renew_subscription_cycle(sub.subscription_id)
                renewed_ids.append(sub.subscription_id)
                total_collected += result["billed_amount"]

        return {
            "renewed_count": len(renewed_ids),
            "renewed_subscription_ids": renewed_ids,
            "total_collected_revenue": round(total_collected, 2),
        }

    # Sistemde gerçekleşen tüm abonelik işlem kayıtlarının kopyasını döndürür
    def get_audit_logs(self) -> list[dict]:
        return [dict(entry) for entry in self._audit_logs]

    # Depo istatistikleri ile işlem günlüklerini birleştirerek yönetici raporu üretir
    def generate_executive_report(self) -> dict:
        repo_stats = self._repository.get_statistics()
        low_balance_subs = self._repository.filter_low_balance(threshold_minutes=120)
        status_groups = self._repository.group_by_status()
        total_billed_events = round(sum(entry["amount"] for entry in self._audit_logs), 2)

        return {
            "summary": repo_stats,
            "status_distribution": {status: len(items) for status, items in status_groups.items()},
            "low_balance_alert_count": len(low_balance_subs),
            "redeemed_promo_count": len(self._redeemed_promos),
            "audit_event_count": len(self._audit_logs),
            "recorded_transaction_volume": total_billed_events,
        }

    # Yeni abonelik kimliğinin biçim kurallarına uygunluğunu denetler
    def _validate_new_subscription_id(self, subscription_id: str) -> None:
        if not SubscriptionBase.is_valid_subscription_id(subscription_id):
            raise InvalidSubscriptionDataError("subscription_id", "en az 4 karakter olmalıdır")

    # Yapılan işlemi zaman damgasıyla denetim günlüğüne ekler
    def _record_event(
        self,
        action: str,
        subscription_id: str,
        player_id: str,
        amount: float,
        note: str = "",
    ) -> None:
        self._audit_logs.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action": action,
                "subscription_id": subscription_id,
                "player_id": player_id,
                "amount": round(float(amount), 2),
                "note": note,
            }
        )