import unittest

from app.modules.module_4.base import AchievementBase, AchievementStatus
from app.modules.module_4.exceptions import InvalidAchievementPointsError


class OrnekBasarim(AchievementBase):
    def check_unlock_condition(self, context: dict) -> bool:
        return context.get("tamamlandi", False)

    def calculate_awarded_points(self) -> int:
        return self.points if self.status == AchievementStatus.UNLOCKED else 0


class BasarimTemelSinifTestleri(unittest.TestCase):
    def test_temel_siniftan_nesne_olusturulamaz(self):
        with self.assertRaises(TypeError):
            AchievementBase("a1", "p1", "g1", 10)

    def test_yeni_basarim_kilitli_baslar(self):
        basarim = OrnekBasarim("a1", "p1", "g1", 1)

        self.assertEqual(basarim.achievement_id, "a1")
        self.assertEqual(basarim.player_id, "p1")
        self.assertEqual(basarim.game_id, "g1")
        self.assertEqual(basarim.points, 1)
        self.assertIs(basarim.status, AchievementStatus.LOCKED)

    def test_gecersiz_baslangic_puani_hata_verir(self):
        for gecersiz_puan in (0, -1, 2.5, "10", True, None):
            with self.subTest(puan=gecersiz_puan):
                with self.assertRaises(InvalidAchievementPointsError):
                    OrnekBasarim("a1", "p1", "g1", gecersiz_puan)

    def test_puan_guncellenebilir(self):
        basarim = OrnekBasarim("a1", "p1", "g1", 10)

        basarim.points = 20

        self.assertEqual(basarim.points, 20)

    def test_gecersiz_atama_eski_puani_korur(self):
        basarim = OrnekBasarim("a1", "p1", "g1", 10)

        with self.assertRaises(InvalidAchievementPointsError):
            basarim.points = 0

        self.assertEqual(basarim.points, 10)
