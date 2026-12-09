import contextlib
import io
import unittest

from app.modules.module_3.base import SubscriptionBase, SubscriptionStatus
from app.modules.module_3.demo import run_demo
from app.modules.module_3.exceptions import (
    InsufficientMinutesError,
    InvalidSubscriptionDataError,
    InvalidSubscriptionStateError,
    SubscriptionNotFoundError,
)
from app.modules.module_3.implementations import (
    BasicSubscription,
    FamilySubscription,
    PremiumSubscription,
    SubscriptionService,
)
from app.modules.module_3.repository import SubscriptionRepository


# Temel, Premium ve Aile abonelik modellerini doğrulayan birim test sınıfı
class TestSubscriptionModels(unittest.TestCase):
    # Temel abonelik ücret, indirim, bonus ve oturum kurallarını doğrular
    def test_basic_subscription_fee_and_rules(self) -> None:
        sub = BasicSubscription(
            subscription_id="SUB-101",
            player_id="PLR-01",
            student_discount_rate=0.20,
            ad_supported=True,
        )
        self.assertEqual(sub.calculate_effective_fee(), 101.93)
        self.assertTrue(sub.can_start_session(120))
        self.assertFalse(sub.can_start_session(240))
        self.assertEqual(sub.apply_weekend_bonus(60), 660)

        limits = sub.get_plan_limits()
        self.assertEqual(limits["plan_type"], "basic")
        self.assertFalse(limits["ray_tracing"])

    # Temel abonelikte geçersiz parametrelerin istisna fırlattığını doğrular
    def test_basic_subscription_validation_errors(self) -> None:
        with self.assertRaises(InvalidSubscriptionDataError):
            BasicSubscription("SUB-102", "PLR-01", max_resolution="4K")
        with self.assertRaises(InvalidSubscriptionDataError):
            BasicSubscription("SUB-103", "PLR-01", student_discount_rate=0.75)
        with self.assertRaises(InvalidSubscriptionDataError):
            BasicSubscription("", "PLR-01")

    # Premium abonelik sadakat indirimi, devreden dakika ve depolama artışını doğrular
    def test_premium_subscription_features(self) -> None:
        sub = PremiumSubscription(
            subscription_id="SUB-201",
            player_id="PLR-02",
            loyalty_months=5,
            priority_level=1,
            cloud_storage_gb=100,
        )
        self.assertEqual(sub.calculate_effective_fee(), 339.91)
        self.assertEqual(sub.calculate_rollover_minutes(600), 600)
        self.assertEqual(sub.upgrade_cloud_storage(100), 200)

        sub.loyalty_months = 15
        sub.priority_level = 2
        self.assertEqual(sub.calculate_effective_fee(), 279.92)

        with self.assertRaises(InvalidSubscriptionDataError):
            sub.upgrade_cloud_storage(25)

    # Aile aboneliğinde üye ekleme, çıkarma, kota ve çoklu üye indirimini doğrular
    def test_family_subscription_members_and_quota(self) -> None:
        sub = FamilySubscription(
            subscription_id="SUB-301",
            player_id="PLR-03",
            max_members=3,
            per_member_minute_limit=300,
            member_ids=["PLR-04"],
        )
        self.assertEqual(sub.calculate_effective_fee(), 484.90)

        sub.add_member("PLR-05")
        self.assertEqual(sub.calculate_effective_fee(), 467.91)
        with self.assertRaises(InvalidSubscriptionDataError):
            sub.add_member("PLR-06")

        remaining = sub.consume_member_minutes("PLR-04", 200)
        self.assertEqual(remaining, 3400)
        with self.assertRaises(InvalidSubscriptionDataError):
            sub.consume_member_minutes("PLR-04", 150)

        sub.reset_member_usage()
        self.assertEqual(sub.member_usage["PLR-04"], 0)
        sub.remove_member("PLR-05")
        self.assertNotIn("PLR-05", sub.member_ids)

    # Durum geçişleri, bakiye kontrolleri ve sözlük dönüşümlerini doğrular
    def test_state_transitions_and_serialization(self) -> None:
        sub = BasicSubscription("SUB-401", "PLR-04", remaining_minutes=100)
        self.assertTrue(SubscriptionBase.is_valid_subscription_id("SUB-401"))
        self.assertFalse(SubscriptionBase.is_valid_subscription_id("A1"))

        sub.transition_status(SubscriptionStatus.ACTIVE)
        sub.transition_status(SubscriptionStatus.SUSPENDED)
        with self.assertRaises(InvalidSubscriptionStateError):
            sub.consume_minutes(10)

        sub.transition_status(SubscriptionStatus.ACTIVE)
        with self.assertRaises(InsufficientMinutesError):
            sub.consume_minutes(500)

        sub.transition_status(SubscriptionStatus.CANCELLED)
        with self.assertRaises(InvalidSubscriptionStateError):
            sub.transition_status(SubscriptionStatus.ACTIVE)

        restored = BasicSubscription.from_dict(sub.to_dict())
        self.assertEqual(restored.subscription_id, sub.subscription_id)
        self.assertEqual(restored.status, SubscriptionStatus.CANCELLED)


# Abonelik deposunun CRUD, filtreleme, sayfalama ve yedekleme işlemlerini test eder
class TestSubscriptionRepository(unittest.TestCase):
    # Her test öncesinde örnek aboneliklerle dolu depo oluşturur
    def setUp(self) -> None:
        self.repo = SubscriptionRepository()
        self.basic = BasicSubscription("SUB-B1", "PLR-1", remaining_minutes=90)
        self.premium = PremiumSubscription("SUB-P1", "PLR-2", remaining_minutes=1500)
        self.family = FamilySubscription("SUB-F1", "PLR-3", member_ids=["PLR-4"])
        self.repo.add(self.basic)
        self.repo.add(self.premium)
        self.repo.add(self.family)

    # Temel ekleme, getirme, mükerrer kayıt ve silme işlemlerini doğrular
    def test_crud_and_duplicate_checks(self) -> None:
        self.assertEqual(self.repo.count(), 3)
        self.assertTrue(self.repo.exists("SUB-P1"))
        self.assertIsNone(self.repo.find_by_id("SUB-YOK"))

        with self.assertRaises(InvalidSubscriptionDataError):
            self.repo.add(BasicSubscription("SUB-B1", "PLR-9"))
        with self.assertRaises(SubscriptionNotFoundError):
            self.repo.get_by_id("SUB-YOK")

        deleted = self.repo.delete("SUB-B1")
        self.assertEqual(deleted.subscription_id, "SUB-B1")
        self.assertEqual(self.repo.count(), 2)

    # Oyuncu indeksi ve aile alt üyesi erişim sorgularını doğrular
    def test_player_indexing_and_family_access(self) -> None:
        direct_subs = self.repo.get_by_player_id("PLR-1")
        self.assertEqual(len(direct_subs), 1)

        member_access = self.repo.get_accessible_by_player("PLR-4")
        self.assertEqual(len(member_access), 1)
        self.assertEqual(member_access[0].subscription_id, "SUB-F1")

        active_sub = self.repo.get_active_subscription_for_player("PLR-4")
        self.assertIsNotNone(active_sub)
        self.assertEqual(active_sub.subscription_id, "SUB-F1")

    # Filtreleme, çoklu arama, sıralama, sayfalama ve istatistikleri doğrular
    def test_filters_search_pagination_and_stats(self) -> None:
        low_balance = self.repo.filter_low_balance(threshold_minutes=120)
        self.assertEqual([s.subscription_id for s in low_balance], ["SUB-B1"])

        search_res = self.repo.search(
            status=SubscriptionStatus.ACTIVE,
            plan_type="premium",
            min_minutes=1000,
        )
        self.assertEqual(len(search_res), 1)
        self.assertEqual(search_res[0].subscription_id, "SUB-P1")

        page = self.repo.paginate(page=1, page_size=2, sort_by="effective_fee", descending=True)
        self.assertEqual(page["total_items"], 3)
        self.assertEqual(page["total_pages"], 2)
        self.assertEqual(page["items"][0].subscription_id, "SUB-F1")

        stats = self.repo.get_statistics()
        self.assertEqual(stats["total_subscriptions"], 3)
        self.assertEqual(stats["plan_breakdown"]["family"], 1)

    # Dışa aktarma ve yeni depoya içe aktarma bütünlüğünü doğrular
    def test_export_and_import_roundtrip(self) -> None:
        exported = self.repo.export_all()
        backup_repo = SubscriptionRepository()
        loaded = backup_repo.import_records(exported)

        self.assertEqual(loaded, 3)
        self.assertEqual(backup_repo.count(), 3)
        self.assertIsInstance(backup_repo.get_by_id("SUB-F1"), FamilySubscription)


# Abonelik servisinin iş akışlarını, promosyonlarını ve faturalamasını test eder
class TestSubscriptionService(unittest.TestCase):
    # Her test öncesinde temiz servis ve depo örneği hazırlar
    def setUp(self) -> None:
        self.repo = SubscriptionRepository()
        self.service = SubscriptionService(repository=self.repo)

    # Oturum yetkilendirme, dakika düşümü ve ek dakika yüklemeyi doğrular
    def test_session_authorization_usage_and_topup(self) -> None:
        self.service.create_family_subscription(
            "SUB-501",
            "PLR-50",
            per_member_minute_limit=200,
            member_ids=["PLR-51"],
        )
        auth_ok = self.service.authorize_player_session("PLR-51", 150)
        self.assertTrue(auth_ok["authorized"])

        usage = self.service.record_session_usage("SUB-501", "PLR-51", 150)
        self.assertEqual(usage["remaining_minutes"], 3450)

        auth_over_quota = self.service.authorize_player_session("PLR-51", 100)
        self.assertFalse(auth_over_quota["authorized"])

        topup = self.service.top_up_minutes("SUB-501", extra_minutes=120, unit_price_per_hour=20.0)
        self.assertEqual(topup["charged_amount"], 40.0)
        self.assertEqual(topup["remaining_minutes"], 3570)

    # Paket yükseltme, promosyon kodu tek kullanımlık kuralı ve mahsup hesabını doğrular
    def test_upgrade_and_promo_code_workflow(self) -> None:
        self.service.create_basic_subscription("SUB-601", "PLR-60")
        promo = self.service.apply_promo_code("SUB-601", "KAROAS10")
        self.assertEqual(promo["applied_code"], "KAROAS10")
        self.assertEqual(promo["remaining_minutes"], 720)

        with self.assertRaises(InvalidSubscriptionDataError):
            self.service.apply_promo_code("SUB-601", "KAROAS10")

        upgrade = self.service.upgrade_to_premium("SUB-601", priority_level=1)
        self.assertEqual(upgrade["new_plan"], "premium")
        self.assertEqual(upgrade["remaining_minutes"], 3120)
        self.assertIsInstance(self.repo.get_by_id("SUB-601"), PremiumSubscription)

    # Dönem yenileme, toplu faturalama ve yönetici raporunu doğrular
    def test_renewal_bulk_billing_and_reporting(self) -> None:
        self.service.create_basic_subscription("SUB-701", "PLR-70")
        self.service.create_premium_subscription("SUB-702", "PLR-71", loyalty_months=0)
        self.service.create_basic_subscription("SUB-703", "PLR-72", start_as_active=True)
        self.service.cancel_subscription("SUB-703")

        billing = self.service.run_bulk_billing_cycle()
        self.assertEqual(billing["renewed_count"], 2)
        self.assertEqual(self.repo.get_by_id("SUB-701").status, SubscriptionStatus.ACTIVE)

        prem = self.repo.get_by_id("SUB-702")
        self.assertEqual(prem.loyalty_months, 1)
        self.assertEqual(prem.remaining_minutes, 3000)

        report = self.service.generate_executive_report()
        self.assertEqual(report["summary"]["total_subscriptions"], 3)
        self.assertEqual(report["status_distribution"]["cancelled"], 1)
        self.assertGreaterEqual(len(self.service.get_audit_logs()), 6)


# Demo senaryosunun hatasız tamamlandığını doğrulayan entegrasyon testi
class TestDemoIntegration(unittest.TestCase):
    # Uçtan uca demo fonksiyonunun geçerli yönetici raporu döndürdüğünü doğrular
    def test_run_demo_completes_successfully(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            report = run_demo()

        self.assertEqual(report["summary"]["total_subscriptions"], 4)
        self.assertEqual(report["summary"]["active_or_trial_count"], 3)
        self.assertGreater(report["audit_event_count"], 10)


if __name__ == "__main__":
    unittest.main()