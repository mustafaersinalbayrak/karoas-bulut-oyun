import math
from app.modules.module_3.base import SubscriptionBase, SubscriptionStatus
from app.modules.module_3.exceptions import (
    InvalidSubscriptionDataError,
    SubscriptionNotFoundError,
)
from app.modules.module_3.implementations import (
    BasicSubscription,
    FamilySubscription,
    PremiumSubscription,
)


# Abonelik kayıtlarını bellekte saklayan ve gelişmiş sorgulama sunan depo sınıfı
class SubscriptionRepository:
    _PLAN_CLASS_MAP = {
        "basic": BasicSubscription,
        "premium": PremiumSubscription,
        "family": FamilySubscription,
    }

    # Boş abonelik deposu ve oyuncu indeksini başlatır
    def __init__(self) -> None:
        self._subscriptions: dict[str, SubscriptionBase] = {}
        self._player_index: dict[str, list[str]] = {}

    # Yeni bir aboneliği kimlik tekilliği kontrolüyle depoya ekler
    def add(self, subscription: SubscriptionBase) -> SubscriptionBase:
        if not isinstance(subscription, SubscriptionBase):
            raise InvalidSubscriptionDataError("subscription", "SubscriptionBase türevi olmalıdır")
        if subscription.subscription_id in self._subscriptions:
            raise InvalidSubscriptionDataError(
                "subscription_id",
                f"bu abonelik kimliği zaten kayıtlı: {subscription.subscription_id}",
            )

        self._subscriptions[subscription.subscription_id] = subscription
        self._index_player(subscription.player_id, subscription.subscription_id)
        return subscription

    # Kimliğe göre aboneliği getirir, kayıt yoksa istisna fırlatır
    def get_by_id(self, subscription_id: str) -> SubscriptionBase:
        if subscription_id not in self._subscriptions:
            raise SubscriptionNotFoundError(subscription_id)
        return self._subscriptions[subscription_id]

    # Kimliğe göre aboneliği arar, bulunamazsa None döndürür
    def find_by_id(self, subscription_id: str) -> SubscriptionBase | None:
        return self._subscriptions.get(subscription_id)

    # Verilen kimliğe sahip bir aboneliğin depoda olup olmadığını kontrol eder
    def exists(self, subscription_id: str) -> bool:
        return subscription_id in self._subscriptions

    # Mevcut bir abonelik kaydını günceller ve oyuncu indeksini senkronize tutar
    def update(self, subscription: SubscriptionBase) -> SubscriptionBase:
        if not isinstance(subscription, SubscriptionBase):
            raise InvalidSubscriptionDataError("subscription", "SubscriptionBase türevi olmalıdır")
        existing = self.get_by_id(subscription.subscription_id)
        if existing.player_id != subscription.player_id:
            self._unindex_player(existing.player_id, subscription.subscription_id)
            self._index_player(subscription.player_id, subscription.subscription_id)

        self._subscriptions[subscription.subscription_id] = subscription
        return subscription

    # Abonelik kayıtlıysa günceller, değilse yeni kayıt olarak ekler
    def upsert(self, subscription: SubscriptionBase) -> SubscriptionBase:
        if not isinstance(subscription, SubscriptionBase):
            raise InvalidSubscriptionDataError("subscription", "SubscriptionBase türevi olmalıdır")
        if subscription.subscription_id in self._subscriptions:
            return self.update(subscription)
        return self.add(subscription)

    # Belirtilen kimlikteki aboneliği depodan ve indekslerden siler
    def delete(self, subscription_id: str) -> SubscriptionBase:
        subscription = self.get_by_id(subscription_id)
        del self._subscriptions[subscription_id]
        self._unindex_player(subscription.player_id, subscription_id)
        return subscription

    # Depodaki tüm abonelik nesnelerini liste olarak döndürür
    def get_all(self) -> list[SubscriptionBase]:
        return list(self._subscriptions.values())

    # Depoda kayıtlı toplam abonelik sayısını döndürür
    def count(self) -> int:
        return len(self._subscriptions)

    # Depodaki tüm kayıtları ve indeksleri temizler
    def clear(self) -> None:
        self._subscriptions.clear()
        self._player_index.clear()

    # Doğrudan ilgili oyuncunun üzerine kayıtlı abonelikleri döndürür
    def get_by_player_id(self, player_id: str) -> list[SubscriptionBase]:
        if not player_id or not player_id.strip():
            raise InvalidSubscriptionDataError("player_id", "boş olamaz")
        sub_ids = self._player_index.get(player_id.strip(), [])
        return [self._subscriptions[sub_id] for sub_id in sub_ids if sub_id in self._subscriptions]

    # Oyuncunun kendi abonelikleri ile alt üye olduğu aile planlarını birlikte döndürür
    def get_accessible_by_player(self, player_id: str) -> list[SubscriptionBase]:
        if not player_id or not player_id.strip():
            raise InvalidSubscriptionDataError("player_id", "boş olamaz")
        cleaned = player_id.strip()
        results: list[SubscriptionBase] = []
        for sub in self._subscriptions.values():
            if sub.player_id == cleaned:
                results.append(sub)
            elif isinstance(sub, FamilySubscription) and cleaned in sub.member_ids:
                results.append(sub)
        return results

    # Oyuncunun oyun başlatabileceği aktif veya deneme durumundaki ilk aboneliği bulur
    def get_active_subscription_for_player(self, player_id: str) -> SubscriptionBase | None:
        accessible = self.get_accessible_by_player(player_id)
        for sub in accessible:
            if sub.status in {SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIAL}:
                return sub
        return None

    # Abonelikleri belirtilen yaşam döngüsü durumuna göre filtreler
    def filter_by_status(self, status: SubscriptionStatus) -> list[SubscriptionBase]:
        if not isinstance(status, SubscriptionStatus):
            raise InvalidSubscriptionDataError("status", "geçersiz abonelik durumu")
        return [sub for sub in self._subscriptions.values() if sub.status == status]

    # Abonelikleri paket türüne (basic, premium, family) göre filtreler
    def filter_by_plan_type(self, plan_type: str) -> list[SubscriptionBase]:
        normalized = plan_type.strip().lower() if isinstance(plan_type, str) else ""
        if normalized not in self._PLAN_CLASS_MAP:
            raise InvalidSubscriptionDataError("plan_type", "basic, premium veya family olmalıdır")
        target_cls = self._PLAN_CLASS_MAP[normalized]
        return [sub for sub in self._subscriptions.values() if isinstance(sub, target_cls)]

    # Kalan oyun dakikası belirtilen alt sınırın üzerinde olan abonelikleri getirir
    def filter_by_min_minutes(self, min_minutes: int) -> list[SubscriptionBase]:
        if min_minutes < 0:
            raise InvalidSubscriptionDataError("min_minutes", "negatif olamaz")
        return [sub for sub in self._subscriptions.values() if sub.remaining_minutes >= min_minutes]

    # Bakiyesi eşik değerin altına düşmüş aktif veya deneme aboneliklerini listeler
    def filter_low_balance(self, threshold_minutes: int = 120) -> list[SubscriptionBase]:
        if threshold_minutes < 0:
            raise InvalidSubscriptionDataError("threshold_minutes", "negatif olamaz")
        active_states = {SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIAL}
        return [
            sub
            for sub in self._subscriptions.values()
            if sub.status in active_states and sub.remaining_minutes <= threshold_minutes
        ]

    # Net aylık ücreti verilen aralıkta yer alan abonelikleri filtreler
    def filter_by_fee_range(self, min_fee: float, max_fee: float) -> list[SubscriptionBase]:
        if min_fee < 0 or max_fee < min_fee:
            raise InvalidSubscriptionDataError("fee_range", "geçersiz ücret aralığı")
        return [
            sub
            for sub in self._subscriptions.values()
            if min_fee <= sub.calculate_effective_fee() <= max_fee
        ]

    # Birden fazla kriteri aynı anda uygulayarak esnek abonelik araması yapar
    def search(
        self,
        status: SubscriptionStatus | None = None,
        plan_type: str | None = None,
        min_minutes: int | None = None,
        max_effective_fee: float | None = None,
    ) -> list[SubscriptionBase]:
        results = list(self._subscriptions.values())
        if status is not None:
            if not isinstance(status, SubscriptionStatus):
                raise InvalidSubscriptionDataError("status", "geçersiz abonelik durumu")
            results = [sub for sub in results if sub.status == status]

        if plan_type is not None:
            normalized = plan_type.strip().lower()
            if normalized not in self._PLAN_CLASS_MAP:
                raise InvalidSubscriptionDataError("plan_type", "basic, premium veya family olmalıdır")
            target_cls = self._PLAN_CLASS_MAP[normalized]
            results = [sub for sub in results if isinstance(sub, target_cls)]

        if min_minutes is not None:
            if min_minutes < 0:
                raise InvalidSubscriptionDataError("min_minutes", "negatif olamaz")
            results = [sub for sub in results if sub.remaining_minutes >= min_minutes]

        if max_effective_fee is not None:
            if max_effective_fee < 0:
                raise InvalidSubscriptionDataError("max_effective_fee", "negatif olamaz")
            results = [sub for sub in results if sub.calculate_effective_fee() <= max_effective_fee]

        return results

    # Abonelikleri seçilen alana göre artan veya azalan sırada döndürür
    def list_sorted(
        self,
        sort_by: str = "subscription_id",
        descending: bool = False,
    ) -> list[SubscriptionBase]:
        key_extractors = {
            "subscription_id": lambda sub: sub.subscription_id,
            "player_id": lambda sub: sub.player_id,
            "monthly_fee": lambda sub: sub.monthly_fee,
            "effective_fee": lambda sub: sub.calculate_effective_fee(),
            "remaining_minutes": lambda sub: sub.remaining_minutes,
            "status": lambda sub: sub.status.value,
        }
        if sort_by not in key_extractors:
            raise InvalidSubscriptionDataError("sort_by", f"desteklenmeyen sıralama alanı: {sort_by}")
        return sorted(self._subscriptions.values(), key=key_extractors[sort_by], reverse=descending)

    # Sıralanmış abonelik listesini sayfalama meta verileriyle birlikte döndürür
    def paginate(
        self,
        page: int = 1,
        page_size: int = 10,
        sort_by: str = "subscription_id",
        descending: bool = False,
    ) -> dict:
        if page < 1:
            raise InvalidSubscriptionDataError("page", "en az 1 olmalıdır")
        if page_size < 1 or page_size > 100:
            raise InvalidSubscriptionDataError("page_size", "1 ile 100 arasında olmalıdır")

        ordered = self.list_sorted(sort_by=sort_by, descending=descending)
        total_items = len(ordered)
        total_pages = math.ceil(total_items / page_size) if total_items > 0 else 1
        start = (page - 1) * page_size
        end = start + page_size
        return {
            "items": ordered[start:end],
            "page": page,
            "page_size": page_size,
            "total_items": total_items,
            "total_pages": total_pages,
        }

    # Tüm abonelikleri durum değerlerine göre sözlük altında gruplar
    def group_by_status(self) -> dict[str, list[SubscriptionBase]]:
        grouped: dict[str, list[SubscriptionBase]] = {status.value: [] for status in SubscriptionStatus}
        for sub in self._subscriptions.values():
            grouped[sub.status.value].append(sub)
        return grouped

    # Tüm abonelikleri paket türlerine göre sözlük altında gruplar
    def group_by_plan_type(self) -> dict[str, list[SubscriptionBase]]:
        grouped: dict[str, list[SubscriptionBase]] = {
            "basic": [],
            "premium": [],
            "family": [],
        }
        for sub in self._subscriptions.values():
            plan_type = self._resolve_plan_type(sub)
            grouped[plan_type].append(sub)
        return grouped

    # Depodaki aboneliklere ait özet gelir, bakiye ve dağılım istatistiklerini hesaplar
    def get_statistics(self) -> dict:
        all_subs = list(self._subscriptions.values())
        total_count = len(all_subs)
        billable_states = {SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIAL}
        billable_subs = [sub for sub in all_subs if sub.status in billable_states]
        total_revenue = round(sum(sub.calculate_effective_fee() for sub in billable_subs), 2)
        average_fee = round(total_revenue / len(billable_subs), 2) if billable_subs else 0.0
        total_minutes = sum(sub.remaining_minutes for sub in all_subs)
        plan_groups = self.group_by_plan_type()

        return {
            "total_subscriptions": total_count,
            "active_or_trial_count": len(billable_subs),
            "total_effective_revenue": total_revenue,
            "average_effective_fee": average_fee,
            "total_remaining_minutes": total_minutes,
            "plan_breakdown": {plan: len(items) for plan, items in plan_groups.items()},
        }

    # Tüm abonelik kayıtlarını serileştirilebilir sözlük listesine dönüştürür
    def export_all(self) -> list[dict]:
        exported: list[dict] = []
        for sub in self._subscriptions.values():
            if hasattr(sub, "to_dict"):
                exported.append(sub.to_dict())
            else:
                exported.append(
                    {
                        "plan_type": self._resolve_plan_type(sub),
                        "subscription_id": sub.subscription_id,
                        "player_id": sub.player_id,
                        "monthly_fee": sub.monthly_fee,
                        "remaining_minutes": sub.remaining_minutes,
                        "status": sub.status.value,
                    }
                )
        return exported

    # Sözlük listesindeki kayıtları uygun alt sınıflara dönüştürerek depoya yükler
    def import_records(self, records: list[dict], overwrite: bool = False) -> int:
        loaded_count = 0
        for item in records:
            plan_type = str(item.get("plan_type", "basic")).strip().lower()
            if plan_type not in self._PLAN_CLASS_MAP:
                raise InvalidSubscriptionDataError("plan_type", f"bilinmeyen paket türü: {plan_type}")
            target_cls = self._PLAN_CLASS_MAP[plan_type]
            sub = target_cls.from_dict(item)
            if overwrite:
                self.upsert(sub)
            else:
                self.add(sub)
            loaded_count += 1
        return loaded_count

    # Oyuncu kimliği indeksine yeni abonelik kaydı ekler
    def _index_player(self, player_id: str, subscription_id: str) -> None:
        if player_id not in self._player_index:
            self._player_index[player_id] = []
        if subscription_id not in self._player_index[player_id]:
            self._player_index[player_id].append(subscription_id)

    # Oyuncu kimliği indeksinden abonelik kaydını çıkarır
    def _unindex_player(self, player_id: str, subscription_id: str) -> None:
        if player_id in self._player_index:
            self._player_index[player_id] = [
                sub_id for sub_id in self._player_index[player_id] if sub_id != subscription_id
            ]
            if not self._player_index[player_id]:
                del self._player_index[player_id]

    # Abonelik nesnesinin paket türü etiketini belirler
    def _resolve_plan_type(self, subscription: SubscriptionBase) -> str:
        if isinstance(subscription, PremiumSubscription):
            return "premium"
        if isinstance(subscription, FamilySubscription):
            return "family"
        return "basic"