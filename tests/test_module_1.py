import unittest

from app.modules.module_1.base import GameBase, GameStatus
from app.modules.module_1.exceptions import (
    InvalidGameDataError,
    InvalidGameStateError,
    InvalidTierError,
)
from app.modules.module_1.implementations import (
    MultiplayerGame,
    SinglePlayerGame,
    VirtualRealityGame,
)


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


if __name__ == "__main__":
    unittest.main()