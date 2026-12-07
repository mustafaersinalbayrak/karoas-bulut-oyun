from pathlib import Path
import tempfile
import unittest

from app.modules.module_1.base import GameBase, GameStatus
from app.modules.module_1.exceptions import (
    CatalogStorageError,
    DuplicateGameError,
    GameNotFoundError,
    GameNotPlayableError,
    InvalidGameDataError,
    InvalidGameStateError,
    InvalidTierError,
)
from app.modules.module_1.implementations import (
    CatalogService,
    MultiplayerGame,
    SinglePlayerGame,
    VirtualRealityGame,
)
from app.modules.module_1.repository import CatalogRepository


# GameBase soyut sınıfı, kapsülleme kuralları ve durum geçişlerini test eden sınıf
class TestGameBaseAndEncapsulation(unittest.TestCase):
    # Soyut temel sınıfın doğrudan örneklenemediğini doğrular
    def test_game_base_cannot_be_instantiated_directly(self) -> None:
        with self.assertRaises(TypeError):
            GameBase("g-01", "Test Oyunu", "action")  # type: ignore[abstract]

    # Başlık, tür ve paket alanlarının kapsülleme ile normalize edildiğini doğrular
    def test_valid_property_normalization(self) -> None:
        game = SinglePlayerGame(
            game_id="  sp-01  ",
            title="  Cyberpunk 2077  ",
            genre="  RPG  ",
            chapter_count=20,
            estimated_hours=45.567,
            min_tier="  PREMIUM ",
        )
        self.assertEqual(game.game_id, "sp-01")
        self.assertEqual(game.title, "Cyberpunk 2077")
        self.assertEqual(game.genre, "rpg")
        self.assertEqual(game.min_tier, "premium")
        self.assertEqual(game.estimated_hours, 45.57)

    # Geçersiz başlık ve paket seviyelerinde özel hata fırlatıldığını doğrular
    def test_invalid_title_and_tier_raise_custom_exceptions(self) -> None:
        with self.assertRaises(InvalidGameDataError):
            SinglePlayerGame("sp-01", "A", "rpg", chapter_count=5, estimated_hours=10)
        with self.assertRaises(InvalidTierError):
            SinglePlayerGame(
                "sp-01", "Valid Title", "rpg", chapter_count=5, estimated_hours=10, min_tier="vip"
            )

    # Negatif veya mantıksal oynanma sayısı atamalarının engellendiğini doğrular
    def test_invalid_play_count_rejected(self) -> None:
        game = SinglePlayerGame("sp-01", "God of War", "action", chapter_count=12, estimated_hours=25)
        with self.assertRaises(InvalidGameDataError):
            game.play_count = -1
        with self.assertRaises(InvalidGameDataError):
            game.play_count = True  # type: ignore[assignment]

    # Yayın durumu yaşam döngüsü geçişlerini ve oynanabilirlik kontrolünü doğrular
    def test_status_lifecycle_and_invalid_transition(self) -> None:
        game = SinglePlayerGame("sp-01", "Alan Wake 2", "horror", chapter_count=10, estimated_hours=18)
        self.assertEqual(game.status, GameStatus.DRAFT)
        self.assertFalse(game.is_playable())

        game.status = GameStatus.PUBLISHED
        self.assertTrue(game.is_playable())
        self.assertEqual(game.increment_play_count(), 1)

        game.status = GameStatus.MAINTENANCE
        self.assertFalse(game.is_playable())

        game.status = GameStatus.REMOVED
        with self.assertRaises(InvalidGameStateError):
            game.status = GameStatus.PUBLISHED


# Oyun alt sınıflarının doğrulama, çok biçimlilik ve serileştirme davranışlarını test eden sınıf
class TestGameSubclassesAndPolymorphism(unittest.TestCase):
    # Tek oyunculu oyun doğrulamalarını ve bölüm süresi hesabını test eder
    def test_single_player_game_validations_and_helpers(self) -> None:
        game = SinglePlayerGame(
            "sp-02", "The Last of Us", "action", chapter_count=12, estimated_hours=15.0
        )
        self.assertEqual(game.estimate_average_chapter_minutes(), 75.0)
        self.assertIn("[Tek Oyunculu]", game.get_compatibility_summary())

        with self.assertRaises(InvalidGameDataError):
            SinglePlayerGame("sp-bad", "Test", "action", chapter_count=0, estimated_hours=10)
        with self.assertRaises(InvalidGameDataError):
            SinglePlayerGame("sp-bad", "Test", "action", chapter_count=5, estimated_hours=0)

    # Çok oyunculu oyun oyuncu kapasitesi ve lobi takım hesabını test eder
    def test_multiplayer_game_validations_and_lobby_slots(self) -> None:
        game = MultiplayerGame(
            "mp-01", "Apex Legends", "fps", max_players=60, supports_crossplay=True, min_tier="premium"
        )
        self.assertEqual(game.calculate_lobby_slots(3), 20)
        resources = game.calculate_resource_requirement()
        self.assertEqual(resources["instance_mode"], "multiplayer_cluster")
        self.assertEqual(resources["tick_rate_hz"], 128)

        with self.assertRaises(InvalidGameDataError):
            MultiplayerGame("mp-bad", "Solo", "fps", max_players=1)
        with self.assertRaises(InvalidGameDataError):
            game.calculate_lobby_slots(100)

    # Sanal gerçeklik oyunu gözlük ve tazeleme hızı kurallarını test eder
    def test_virtual_reality_game_validations_and_refresh_mode(self) -> None:
        vr_game = VirtualRealityGame(
            "vr-01", "Beat Saber", "rhythm", required_headset="Meta_Quest_3", min_fps=120
        )
        self.assertEqual(vr_game.required_headset, "meta_quest_3")
        self.assertTrue(vr_game.is_high_refresh_mode())
        self.assertEqual(vr_game.calculate_resource_requirement()["max_motion_latency_ms"], 12)

        with self.assertRaises(InvalidGameDataError):
            VirtualRealityGame("vr-bad", "Test VR", "action", required_headset="unknown_vr")
        with self.assertRaises(InvalidGameDataError):
            VirtualRealityGame("vr-bad", "Test VR", "action", required_headset="psvr2", min_fps=60)

    # Tüm alt sınıfların sözlük dönüşümü ile kayıpsız geri yüklendiğini doğrular
    def test_serialization_round_trip_for_all_subclasses(self) -> None:
        samples = [
            SinglePlayerGame("sp-10", "Hades", "roguelike", chapter_count=4, estimated_hours=22.5),
            MultiplayerGame("mp-10", "Counter-Strike 2", "fps", max_players=10, supports_crossplay=False),
            VirtualRealityGame("vr-10", "Half-Life: Alyx", "action", required_headset="valve_index", min_fps=90),
        ]
        for original in samples:
            payload = original.to_dict()
            restored = original.__class__.from_dict(payload)
            self.assertEqual(restored.game_id, original.game_id)
            self.assertEqual(restored.title, original.title)
            self.assertEqual(restored.calculate_resource_requirement(), original.calculate_resource_requirement())


# CatalogRepository CRUD, filtreleme ve JSON kalıcılık işlemlerini test eden sınıf
class TestCatalogRepository(unittest.TestCase):
    # Ekleme, güncelleme, silme ve mükerrer/eksik kayıt istisnalarını doğrular
    def test_crud_operations_and_duplicate_or_missing_errors(self) -> None:
        repo = CatalogRepository()
        game = SinglePlayerGame("sp-01", "Witcher 3", "rpg", chapter_count=30, estimated_hours=50.0)

        repo.add(game)
        self.assertTrue(repo.exists("sp-01"))
        self.assertEqual(repo.count(), 1)
        self.assertEqual(repo.get_by_id("sp-01").title, "Witcher 3")
        self.assertIsNone(repo.find_by_id("olmayan-id"))

        with self.assertRaises(DuplicateGameError):
            repo.add(game)

        updated = SinglePlayerGame(
            "sp-01", "Witcher 3: GOTY", "rpg", chapter_count=36, estimated_hours=65.0
        )
        repo.update(updated)
        self.assertEqual(repo.get_by_id("sp-01").title, "Witcher 3: GOTY")

        deleted = repo.delete("sp-01")
        self.assertEqual(deleted.game_id, "sp-01")
        self.assertEqual(repo.count(), 0)

        with self.assertRaises(GameNotFoundError):
            repo.get_by_id("sp-01")

    # Tür, yayın durumu ve abonelik paketine göre filtrelemeyi doğrular
    def test_filtering_by_genre_status_and_tier(self) -> None:
        repo = CatalogRepository()
        g1 = SinglePlayerGame("sp-1", "Skyrim", "rpg", 20, 60.0, min_tier="basic", status=GameStatus.PUBLISHED)
        g2 = MultiplayerGame("mp-1", "Overwatch", "fps", 10, min_tier="basic", status=GameStatus.DRAFT)
        g3 = VirtualRealityGame("vr-1", "Pavlov VR", "fps", "psvr2", min_tier="premium", status=GameStatus.PUBLISHED)
        for item in (g1, g2, g3):
            repo.add(item)

        self.assertEqual(len(repo.filter_by_genre("FPS")), 2)
        self.assertEqual(len(repo.filter_by_status(GameStatus.PUBLISHED)), 2)
        self.assertEqual(len(repo.filter_by_tier("premium")), 1)
        self.assertEqual(repo.count_by_status()["published"], 2)

        with self.assertRaises(InvalidGameDataError):
            repo.filter_by_genre("   ")
        with self.assertRaises(InvalidTierError):
            repo.filter_by_tier("ultra")

    # JSON kaydetme, geri yükleme ve bozuk/eksik dosya hatalarını doğrular
    def test_json_save_and_load_round_trip_and_storage_errors(self) -> None:
        repo = CatalogRepository()
        repo.add(SinglePlayerGame("sp-1", "Portal 2", "puzzle", 9, 8.5, status=GameStatus.PUBLISHED))
        repo.add(VirtualRealityGame("vr-1", "Superhot VR", "action", "meta_quest_3", 90))

        with tempfile.TemporaryDirectory() as tmp_dir:
            json_path = Path(tmp_dir) / "nested" / "catalog.json"
            repo.save_to_json(json_path)

            restored = CatalogRepository()
            loaded = restored.load_from_json(json_path)
            self.assertEqual(loaded, 2)
            self.assertIsInstance(restored.get_by_id("sp-1"), SinglePlayerGame)
            self.assertIsInstance(restored.get_by_id("vr-1"), VirtualRealityGame)

            broken_path = Path(tmp_dir) / "broken.json"
            broken_path.write_text("{gecersiz-json", encoding="utf-8")
            with self.assertRaises(CatalogStorageError):
                restored.load_from_json(broken_path)

            with self.assertRaises(CatalogStorageError):
                restored.load_from_json(Path(tmp_dir) / "yok.json")


# CatalogService iş kuralları, erişim kontrolü ve çok biçimli raporları test eden sınıf
class TestCatalogService(unittest.TestCase):
    # Yayın durumu ve abonelik paketine göre oturum başlatma kurallarını doğrular
    def test_lifecycle_and_tier_access_control(self) -> None:
        service = CatalogService()
        vr_game = VirtualRealityGame(
            "vr-1", "Half-Life: Alyx", "action", required_headset="valve_index", min_fps=120, min_tier="premium"
        )
        service.register_game(vr_game)

        # Taslak durumdayken erişim kapalıdır
        self.assertFalse(service.can_user_access("vr-1", "family"))
        with self.assertRaises(GameNotPlayableError):
            service.launch_session("vr-1", "family")

        # Yayına alındıktan sonra basic paket reddedilir, premium ve family kabul edilir
        service.publish_game("vr-1")
        self.assertFalse(service.can_user_access("vr-1", "basic"))
        self.assertTrue(service.can_user_access("vr-1", "premium"))
        self.assertTrue(service.can_user_access("vr-1", "family"))

        with self.assertRaises(InvalidTierError):
            service.launch_session("vr-1", "basic")

        session = service.launch_session("vr-1", "premium")
        self.assertEqual(session["play_count"], 1)
        self.assertEqual(session["allocated_resources"]["cpu_cores"], 16)

    # Farklı oyun türleri üzerinde çok biçimli toplam kaynak hesabını doğrular
    def test_polymorphic_resource_footprint_calculation(self) -> None:
        service = CatalogService()
        service.register_game(SinglePlayerGame("sp-1", "Witcher 3", "rpg", 10, 30.0, min_tier="basic"))
        service.register_game(MultiplayerGame("mp-1", "Valorant", "fps", 10, supports_crossplay=False))
        service.register_game(VirtualRealityGame("vr-1", "Alyx", "action", "valve_index", min_fps=120))

        service.publish_game("sp-1")
        service.publish_game("vr-1")

        published_footprint = service.calculate_total_resource_footprint(only_published=True)
        self.assertEqual(published_footprint["evaluated_games"], 2)
        self.assertEqual(published_footprint["total_cpu_cores"], 20)
        self.assertEqual(published_footprint["total_ram_gb"], 40)

        all_footprint = service.calculate_total_resource_footprint(only_published=False)
        self.assertEqual(all_footprint["evaluated_games"], 3)
        self.assertEqual(all_footprint["total_cpu_cores"], 26)
        self.assertEqual(all_footprint["total_ram_gb"], 56)

    # Başlık araması, popüler oyun sıralaması ve katalog özetini doğrular
    def test_search_popular_games_and_catalog_summary(self) -> None:
        service = CatalogService()
        service.register_game(
            SinglePlayerGame("sp-1", "Red Dead Redemption 2", "action", 20, 55.0, play_count=40, status=GameStatus.PUBLISHED)
        )
        service.register_game(
            MultiplayerGame("mp-1", "Rocket League", "sports", 8, play_count=95, status=GameStatus.PUBLISHED)
        )
        service.register_game(
            SinglePlayerGame("sp-2", "Red Alert 2", "strategy", 14, 18.0, play_count=10, status=GameStatus.DRAFT)
        )

        matches = service.search_by_title("red")
        self.assertEqual(len(matches), 2)

        popular = service.get_popular_games(limit=2, only_published=True)
        self.assertEqual([g.game_id for g in popular], ["mp-1", "sp-1"])

        summary = service.get_catalog_summary()
        self.assertEqual(summary["total_games"], 3)
        self.assertEqual(summary["total_play_count"], 145)

        with self.assertRaises(InvalidGameDataError):
            service.search_by_title("")
        with self.assertRaises(InvalidGameDataError):
            service.get_popular_games(limit=0)


if __name__ == "__main__":
    unittest.main()