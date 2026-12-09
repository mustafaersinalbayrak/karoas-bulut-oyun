import tempfile
import unittest
from pathlib import Path

from app.modules.module_2.base import GameSessionBase, SessionStatus
from app.modules.module_2.exceptions import (
    ConcurrentSessionError,
    DuplicateSessionError,
    GameNotPlayableError,
    InsufficientSubscriptionError,
    InvalidSessionStateError,
    SessionNotFoundError,
    SessionStorageError,
    SessionValidationError,
)
from app.modules.module_2.implementations import (
    HighQualitySession,
    LowLatencySession,
    SessionService,
    StandardSession,
)
from app.modules.module_2.repository import SessionRepository


# Entegrasyon testleri için sahte katalog servisi.
class FakeCatalogService:
    # Oynanabilir oyun kümesi ve sayaç sözlüğü ile sahte servisi başlatır.
    def __init__(self, playable_games: set[str]) -> None:
        self.playable_games = playable_games
        self.play_counts: dict[str, int] = {}

    # Oyunun yayında olup olmadığını döndürür.
    def is_game_playable(self, game_id: str) -> bool:
        return game_id in self.playable_games

    # Oyunun oynanma sayısını bir artırır.
    def increment_play_count(self, game_id: str) -> int:
        self.play_counts[game_id] = self.play_counts.get(game_id, 0) + 1
        return self.play_counts[game_id]


# Entegrasyon testleri için sahte abonelik servisi.
class FakeSubscriptionService:
    # Oyuncuların kalan dakikalarını tutan sözlükle sahte servisi başlatır.
    def __init__(self, balances: dict[str, int]) -> None:
        self.balances = balances

    # Oyuncunun aktif aboneliği ve yeterli dakikası olup olmadığını kontrol eder.
    def has_active_subscription(self, player_id: str, min_minutes: int = 1) -> bool:
        return self.balances.get(player_id, 0) >= min_minutes

    # Oyuncunun kalan dakikasından oynanan süreyi düşer.
    def deduct_remaining_minutes(self, player_id: str, minutes: int) -> int:
        self.balances[player_id] = max(0, self.balances.get(player_id, 0) - minutes)
        return self.balances[player_id]


# Entegrasyon testleri için sahte başarım servisi.
class FakeAchievementService:
    # Gelen oturum çağrılarını kaydetmek için boş liste oluşturur.
    def __init__(self) -> None:
        self.records: list[tuple[str, str, int]] = []

    # Tamamlanan oturum bilgisiyle örnek başarım listesi döndürür.
    def update_progress_from_session(
        self, player_id: str, game_id: str, duration_minutes: int
    ) -> list[str]:
        self.records.append((player_id, game_id, duration_minutes))
        return ["ACH-FIRST-CLOUD-SESSION"] if duration_minutes >= 30 else []


# Oturum oluşturma, kapsülleme, sınıf ve statik metot testleri.
class TestSessionCreationAndValidation(unittest.TestCase):
    # Üç alt sınıfın geçerli değerlerle doğru oluşturulduğunu test eder.
    def test_create_all_subclasses_successfully(self) -> None:
        s1 = StandardSession("S1", "P1", "G1", resolution="720p", base_rate=0.1)
        s2 = HighQualitySession("S2", "P2", "G2", bitrate_mbps=50, hdr_enabled=False)
        s3 = LowLatencySession("S3", "P3", "G3", target_latency_ms=10, edge_region="eu-central")
        self.assertEqual(s1.resolution, "720p")
        self.assertEqual(s2.bitrate_mbps, 50)
        self.assertEqual(s3.edge_region, "eu-central")

    # Soyut taban sınıfın doğrudan örneklenemediğini test eder.
    def test_abstract_base_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            GameSessionBase("S0", "P0", "G0")  # type: ignore[abstract]

    # Boş kimlik veya negatif süre verildiğinde doğrulama hatası fırlatıldığını test eder.
    def test_invalid_base_fields_raise_validation_error(self) -> None:
        with self.assertRaises(SessionValidationError):
            StandardSession("   ", "P1", "G1")
        with self.assertRaises(SessionValidationError):
            StandardSession("S1", "", "G1")
        with self.assertRaises(SessionValidationError):
            StandardSession("S1", "P1", "G1", duration_minutes=-5)
        with self.assertRaises(SessionValidationError):
            StandardSession("S1", "P1", "G1", duration_minutes=True)  # type: ignore[arg-type]

    # Alt sınıflara özgü geçersiz parametrelerin reddedildiğini test eder.
    def test_invalid_subclass_fields_raise_validation_error(self) -> None:
        with self.assertRaises(SessionValidationError):
            StandardSession("S1", "P1", "G1", resolution="480p")
        with self.assertRaises(SessionValidationError):
            HighQualitySession("S2", "P1", "G1", bitrate_mbps=150)
        with self.assertRaises(SessionValidationError):
            HighQualitySession("S2", "P1", "G1", hdr_enabled="yes")  # type: ignore[arg-type]
        with self.assertRaises(SessionValidationError):
            LowLatencySession("S3", "P1", "G1", target_latency_ms=2)
        with self.assertRaises(SessionValidationError):
            LowLatencySession("S3", "P1", "G1", edge_region="mars-north")

    # Sınıf metotları ve statik metotların beklenen çıktıları ürettiğini test eder.
    def test_classmethods_and_staticmethods(self) -> None:
        queued = HighQualitySession.create_queued_session("P1", "G1", bitrate_mbps=40)
        self.assertTrue(queued.session_id.startswith("SES-"))
        self.assertEqual(queued.status, SessionStatus.QUEUED)

        rebuilt = HighQualitySession.from_dict(queued.to_dict())
        self.assertEqual(rebuilt, queued)
        self.assertEqual(rebuilt.bitrate_mbps, 40)

        transitions = GameSessionBase.get_allowed_transitions(SessionStatus.RUNNING)
        self.assertEqual(transitions, ["finished", "paused"])
        self.assertEqual(GameSessionBase.format_duration(125), "2 sa 5 dk")
        self.assertEqual(GameSessionBase.format_duration(45), "45 dk")


# Oturum durum geçiş matrisi testleri.
class TestSessionStateTransitions(unittest.TestCase):
    # Geçerli tam yaşam döngüsü geçişlerini test eder.
    def test_valid_full_lifecycle_transitions(self) -> None:
        session = StandardSession("S1", "P1", "G1")
        self.assertEqual(session.status, SessionStatus.QUEUED)
        session.status = SessionStatus.RUNNING
        self.assertIsNotNone(session.started_at)
        session.status = SessionStatus.PAUSED
        self.assertEqual(session.pause_count, 1)
        session.status = SessionStatus.RUNNING
        session.status = SessionStatus.FINISHED
        self.assertIsNotNone(session.ended_at)
        self.assertFalse(session.is_active())

    # Geçersiz durum geçişlerinin InvalidSessionStateError fırlattığını test eder.
    def test_invalid_transitions_raise_error(self) -> None:
        session = StandardSession("S2", "P1", "G1")
        with self.assertRaises(InvalidSessionStateError):
            session.status = SessionStatus.PAUSED

        session.status = SessionStatus.RUNNING
        session.status = SessionStatus.FINISHED

        with self.assertRaises(InvalidSessionStateError):
            session.status = SessionStatus.RUNNING
        with self.assertRaises(InvalidSessionStateError):
            session.status = SessionStatus.PAUSED
        with self.assertRaises(InvalidSessionStateError):
            session.add_duration(10)


# Maliyet hesaplama ve çok biçimlilik testleri.
class TestServerCostAndPolymorphism(unittest.TestCase):
    # Her alt sınıfın kendi formülüyle doğru maliyet hesapladığını test eder.
    def test_cost_calculation_per_subclass(self) -> None:
        s_std = StandardSession("S1", "P1", "G1", duration_minutes=60, resolution="1080p", base_rate=0.08)
        s_hq = HighQualitySession("S2", "P2", "G2", duration_minutes=60, bitrate_mbps=45, hdr_enabled=True)
        s_ll = LowLatencySession("S3", "P3", "G3", duration_minutes=60, target_latency_ms=10)

        self.assertAlmostEqual(s_std.calculate_server_cost(), 6.0)
        self.assertAlmostEqual(s_hq.calculate_server_cost(), 14.4)
        self.assertAlmostEqual(s_ll.calculate_server_cost(), 11.34)

    # Servis çok biçimlilik metotlarının karışık oturum listesinde çalıştığını test eder.
    def test_polymorphic_service_methods(self) -> None:
        service = SessionService()
        s1 = StandardSession("S1", "P1", "G1", duration_minutes=30, resolution="720p", base_rate=0.10)
        s2 = HighQualitySession("S2", "P2", "G2", duration_minutes=30, bitrate_mbps=40, hdr_enabled=False)
        s3 = LowLatencySession("S3", "P3", "G3", duration_minutes=30, target_latency_ms=25)

        for item in (s1, s2, s3):
            service.repository.add(item)

        total = service.calculate_total_server_cost([s1, s2, s3])
        expected = round(s1.calculate_server_cost() + s2.calculate_server_cost() + s3.calculate_server_cost(), 2)
        self.assertEqual(total, expected)

        bw_hq = service.estimate_bandwidth(s2)
        self.assertEqual(bw_hq["profile"], "high_quality")
        self.assertGreater(bw_hq["estimated_mbps"], 40.0)

        report = service.generate_quality_report()
        self.assertEqual(set(report.keys()), {"standard", "high_quality", "low_latency"})


# Repository CRUD, filtreleme ve JSON kalıcılık testleri.
class TestSessionRepository(unittest.TestCase):
    # Her test öncesi örnek kayıtlarla yeni depo hazırlar.
    def setUp(self) -> None:
        self.repo = SessionRepository()
        self.s1 = StandardSession("S1", "P1", "G1", status=SessionStatus.RUNNING)
        self.s2 = HighQualitySession("S2", "P1", "G2", status=SessionStatus.FINISHED)
        self.s3 = LowLatencySession("S3", "P2", "G1", status=SessionStatus.PAUSED)
        self.repo.add(self.s1)
        self.repo.add(self.s2)
        self.repo.add(self.s3)

    # Ekleme, bulma, silme ve çakışma/bulunamama hatalarını test eder.
    def test_crud_and_errors(self) -> None:
        self.assertEqual(self.repo.count_all(), 3)
        self.assertEqual(self.repo.get_by_id("S1"), self.s1)
        with self.assertRaises(DuplicateSessionError):
            self.repo.add(self.s1)
        removed = self.repo.delete("S2")
        self.assertEqual(removed.session_id, "S2")
        with self.assertRaises(SessionNotFoundError):
            self.repo.get_by_id("S2")

    # Oyuncu, oyun, durum, tür filtreleri ve aktif oturum sayısını test eder.
    def test_filters_and_active_count(self) -> None:
        self.assertEqual(len(self.repo.filter_by_player("P1")), 2)
        self.assertEqual(len(self.repo.filter_by_game("G1")), 2)
        self.assertEqual(len(self.repo.filter_by_status(SessionStatus.RUNNING)), 1)
        self.assertEqual(len(self.repo.filter_by_type(LowLatencySession)), 1)
        self.assertEqual(self.repo.count_active_sessions(), 2)

    # JSON kaydetme, yeniden yükleme ve eksik dosya hatasını test eder.
    def test_json_persistence_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_path = Path(tmp_dir) / "sessions.json"
            self.assertEqual(self.repo.save_to_json(file_path), 3)

            restored = SessionRepository()
            self.assertEqual(restored.load_from_json(file_path), 3)
            self.assertIsInstance(restored.get_by_id("S1"), StandardSession)
            self.assertIsInstance(restored.get_by_id("S2"), HighQualitySession)
            self.assertIsInstance(restored.get_by_id("S3"), LowLatencySession)

            with self.assertRaises(SessionStorageError):
                restored.load_from_json(Path(tmp_dir) / "missing.json")


# Servis iş kuralları ve diğer modüllerle entegrasyon testleri.
class TestSessionServiceAndIntegration(unittest.TestCase):
    # Eş zamanlı oturum limitinin ihlal edildiğinde hata fırlattığını test eder.
    def test_concurrent_session_limit_enforced(self) -> None:
        service = SessionService(max_concurrent_per_player=1)
        service.start_session(StandardSession("S1", "P1", "G1"))
        with self.assertRaises(ConcurrentSessionError):
            service.start_session(LowLatencySession("S2", "P1", "G2"))

    # Katalog, abonelik ve başarım servisleriyle tam entegrasyon akışını test eder.
    def test_full_cross_module_integration_flow(self) -> None:
        catalog = FakeCatalogService(playable_games={"G1"})
        subscription = FakeSubscriptionService(balances={"P1": 120})
        achievement = FakeAchievementService()
        service = SessionService()

        session = HighQualitySession("S-INT-1", "P1", "G1", bitrate_mbps=50)
        service.start_session(session, catalog_service=catalog, subscription_service=subscription)
        self.assertEqual(catalog.play_counts["G1"], 1)

        service.pause_session("S-INT-1")
        service.resume_session("S-INT-1")
        result = service.finish_session(
            "S-INT-1",
            played_minutes=40,
            subscription_service=subscription,
            achievement_service=achievement,
        )

        self.assertEqual(result["remaining_minutes"], 80)
        self.assertEqual(result["unlocked_achievements"], ["ACH-FIRST-CLOUD-SESSION"])
        self.assertEqual(len(achievement.records), 1)

    # Yayında olmayan oyun veya yetersiz abonelik durumunda oturumun engellendiğini test eder.
    def test_integration_blocks_unplayable_game_or_inactive_subscription(self) -> None:
        catalog = FakeCatalogService(playable_games={"G1"})
        subscription = FakeSubscriptionService(balances={"P1": 60, "P2": 0})
        service = SessionService()

        with self.assertRaises(GameNotPlayableError):
            service.start_session(
                StandardSession("S-ERR-1", "P1", "G-DRAFT"),
                catalog_service=catalog,
                subscription_service=subscription,
            )

        with self.assertRaises(InsufficientSubscriptionError):
            service.start_session(
                StandardSession("S-ERR-2", "P2", "G1"),
                catalog_service=catalog,
                subscription_service=subscription,
            )


if __name__ == "__main__":
    unittest.main()
