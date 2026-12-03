import unittest

from app.modules.module_4.base import AchievementBase, AchievementStatus
from app.modules.module_4.exceptions import (
    AchievementAlreadyUnlockedError,
    InvalidAchievementIdError,
    InvalidAchievementPointsError,
    InvalidAchievementRuleError,
    InvalidAchievementStateError,
)
from app.modules.module_4.implementations import (
    SkillAchievement,
    SocialAchievement,
    StoryAchievement,
)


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

    def test_gecersiz_kimlikler_hata_verir(self):
        for alan in ("achievement_id", "player_id", "game_id"):
            for gecersiz_kimlik in ("", " \t", 42, None):
                with self.subTest(alan=alan, kimlik=gecersiz_kimlik):
                    kimlikler = {"achievement_id": "a1", "player_id": "p1", "game_id": "g1"}
                    kimlikler[alan] = gecersiz_kimlik
                    with self.assertRaises(InvalidAchievementIdError):
                        OrnekBasarim(points=10, **kimlikler)

    def test_basarim_sirayla_acilip_geri_alinabilir(self):
        basarim = OrnekBasarim("a1", "p1", "g1", 10)

        basarim.status = AchievementStatus.IN_PROGRESS
        self.assertIs(basarim.status, AchievementStatus.IN_PROGRESS)
        basarim.status = AchievementStatus.UNLOCKED
        self.assertIs(basarim.status, AchievementStatus.UNLOCKED)
        basarim.status = AchievementStatus.REVOKED
        self.assertIs(basarim.status, AchievementStatus.REVOKED)

    def test_kilitli_basarim_dogrudan_acilamaz(self):
        basarim = OrnekBasarim("a1", "p1", "g1", 10)

        with self.assertRaises(InvalidAchievementStateError):
            basarim.status = AchievementStatus.UNLOCKED

        self.assertIs(basarim.status, AchievementStatus.LOCKED)

    def test_durum_olarak_metin_atanamaz(self):
        basarim = OrnekBasarim("a1", "p1", "g1", 10)

        with self.assertRaises(InvalidAchievementStateError):
            basarim.status = "in_progress"

        self.assertIs(basarim.status, AchievementStatus.LOCKED)

    def test_ayni_basarim_ikinci_kez_acilamaz(self):
        basarim = OrnekBasarim("a1", "p1", "g1", 10)
        basarim.status = AchievementStatus.IN_PROGRESS
        basarim.status = AchievementStatus.UNLOCKED

        with self.assertRaises(AchievementAlreadyUnlockedError):
            basarim.status = AchievementStatus.UNLOCKED

        self.assertIs(basarim.status, AchievementStatus.UNLOCKED)

    def test_geri_alinan_basarimin_durumu_degisemez(self):
        basarim = OrnekBasarim("a1", "p1", "g1", 10)
        basarim.status = AchievementStatus.IN_PROGRESS
        basarim.status = AchievementStatus.UNLOCKED
        basarim.status = AchievementStatus.REVOKED

        for yeni_durum in AchievementStatus:
            with self.subTest(durum=yeni_durum):
                with self.assertRaises(InvalidAchievementStateError):
                    basarim.status = yeni_durum

        self.assertIs(basarim.status, AchievementStatus.REVOKED)


class BasarimTurleriTestleri(unittest.TestCase):
    def setUp(self):
        self.hikaye = StoryAchievement("h1", "p1", "g1", 20, "İlk Bölüm")
        self.beceri = SkillAchievement("b1", "p1", "g1", 30, 100, 1.5)
        self.sosyal = SocialAchievement("s1", "p1", "g1", 15, 3, 2)

    def test_hikaye_dogru_bolum_yuzde_yuz_olunca_acilabilir(self):
        self.assertFalse(self.hikaye.check_unlock_condition({}))
        self.assertFalse(self.hikaye.check_unlock_condition(
            {"chapter_name": "İlk Bölüm", "completion_percent": 99.5}
        ))
        self.assertFalse(self.hikaye.check_unlock_condition(
            {"chapter_name": "Son Bölüm", "completion_percent": 100}
        ))
        self.assertFalse(self.hikaye.check_unlock_condition(
            {"chapter_name": "İlk Bölüm", "completion_percent": "100"}
        ))
        self.assertTrue(self.hikaye.check_unlock_condition(
            {"chapter_name": "İlk Bölüm", "completion_percent": 100}
        ))

    def test_hikaye_kayitli_tamamlanma_yuzdesini_kullanabilir(self):
        self.hikaye.completion_percent = 100

        self.assertTrue(self.hikaye.check_unlock_condition({"chapter_name": "İlk Bölüm"}))
        self.assertIs(self.hikaye.status, AchievementStatus.LOCKED)

    def test_beceri_hedef_skor_ve_uzerini_kabul_eder(self):
        for skor in (None, 99, True, "100"):
            with self.subTest(skor=skor):
                self.assertFalse(self.beceri.check_unlock_condition({"score": skor}))
        self.assertTrue(self.beceri.check_unlock_condition({"score": 100}))
        self.assertTrue(self.beceri.check_unlock_condition({"score": 101}))

    def test_sosyal_basarim_iki_kosulu_da_kontrol_eder(self):
        for arkadas, oturum in ((2, 2), (3, 1), ("3", 2), (3, True)):
            with self.subTest(arkadas=arkadas, oturum=oturum):
                self.assertFalse(self.sosyal.check_unlock_condition(
                    {"friend_count": arkadas, "coop_sessions": oturum}
                ))
        self.assertTrue(self.sosyal.check_unlock_condition(
            {"friend_count": 3, "coop_sessions": 2}
        ))

    def test_sosyal_basarim_yalnizca_arkadas_sayisina_bakabilir(self):
        basarim = SocialAchievement("s2", "p1", "g1", 10, 3)

        self.assertTrue(basarim.check_unlock_condition({"friend_count": 3}))

    def test_alt_siniflar_gecersiz_alanlari_reddeder(self):
        durumlar = (
            (self.hikaye, "chapter_name", "  ", "İlk Bölüm"),
            (self.hikaye, "completion_percent", -1, 0),
            (self.hikaye, "completion_percent", 101, 0),
            (self.hikaye, "completion_percent", True, 0),
            (self.beceri, "target_score", 0, 100),
            (self.beceri, "difficulty_multiplier", 0, 1.5),
            (self.beceri, "difficulty_multiplier", float("inf"), 1.5),
            (self.beceri, "difficulty_multiplier", float("nan"), 1.5),
            (self.sosyal, "required_friends", 0, 3),
            (self.sosyal, "coop_sessions", -1, 2),
        )
        for basarim, alan, gecersiz_deger, eski_deger in durumlar:
            with self.subTest(alan=alan, deger=gecersiz_deger):
                with self.assertRaises(InvalidAchievementRuleError):
                    setattr(basarim, alan, gecersiz_deger)
                self.assertEqual(getattr(basarim, alan), eski_deger)

    def test_her_tur_ayni_metotlarla_kosul_ve_puan_hesaplar(self):
        durumlar = (
            (self.hikaye, {"chapter_name": "İlk Bölüm", "completion_percent": 100}, 20),
            (self.beceri, {"score": 100}, 45),
            (self.sosyal, {"friend_count": 3, "coop_sessions": 2}, 15),
        )
        for basarim, baglam, beklenen_puan in durumlar:
            with self.subTest(basarim=basarim.achievement_id):
                self.assertTrue(basarim.check_unlock_condition(baglam))
                self.assertEqual(basarim.calculate_awarded_points(), 0)
                basarim.status = AchievementStatus.IN_PROGRESS
                self.assertEqual(basarim.calculate_awarded_points(), 0)
                basarim.status = AchievementStatus.UNLOCKED
                self.assertEqual(basarim.calculate_awarded_points(), beklenen_puan)
                basarim.status = AchievementStatus.REVOKED
                self.assertEqual(basarim.calculate_awarded_points(), 0)

    def test_kesirli_beceri_puani_tam_sayi_olarak_hesaplanir(self):
        self.beceri.status = AchievementStatus.IN_PROGRESS
        self.beceri.status = AchievementStatus.UNLOCKED
        self.beceri.points = 10
        self.beceri.difficulty_multiplier = 0.3
        self.assertEqual(self.beceri.calculate_awarded_points(), 3)

        self.beceri.points = 11
        self.assertEqual(self.beceri.calculate_awarded_points(), 3)
