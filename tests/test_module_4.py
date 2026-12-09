import json
import unittest

from app.modules.module_4.base import AchievementBase, AchievementStatus
from app.modules.module_4.exceptions import (
    AchievementAlreadyUnlockedError,
    AchievementConditionNotMetError,
    AchievementNotFoundError,
    DuplicateAchievementError,
    DuplicateFriendshipError,
    FriendshipNotFoundError,
    InvalidAchievementIdError,
    InvalidAchievementPointsError,
    InvalidAchievementRecordError,
    InvalidAchievementRuleError,
    InvalidAchievementStateError,
    SelfFriendshipError,
)
from app.modules.module_4.implementations import (
    AchievementService,
    SkillAchievement,
    SocialAchievement,
    StoryAchievement,
)
from app.modules.module_4.repository import AchievementRepository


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


class BasarimDeposuTestleri(unittest.TestCase):
    def setUp(self):
        self.depo = AchievementRepository()
        self.hikaye = StoryAchievement("h1", "p1", "g1", 20, "İlk Bölüm")
        self.beceri = SkillAchievement("b1", "p1", "g2", 30, 100)
        self.sosyal = SocialAchievement("s1", "p2", "g1", 15, 3)

    def test_yeni_depo_bos_baslar(self):
        self.assertEqual(self.depo.list_all(), [])
        self.assertEqual(self.depo.filter_by_player("p1"), [])
        self.assertEqual(self.depo.filter_by_game("g1"), [])

    def test_farkli_turler_eklenip_kimlikle_bulunabilir(self):
        for basarim in (self.hikaye, self.beceri, self.sosyal):
            with self.subTest(kimlik=basarim.achievement_id):
                self.depo.add(basarim)
                self.assertIs(self.depo.get_by_id(basarim.achievement_id), basarim)

        self.assertEqual(self.depo.list_all(), [self.hikaye, self.beceri, self.sosyal])

    def test_ayni_kimlikle_ekleme_eski_kaydi_degistirmez(self):
        self.depo.add(self.hikaye)
        cakisan_basarim = SkillAchievement("h1", "p2", "g2", 30, 100)

        with self.assertRaises(DuplicateAchievementError):
            self.depo.add(cakisan_basarim)

        self.assertIs(self.depo.get_by_id("h1"), self.hikaye)
        self.assertEqual(self.depo.list_all(), [self.hikaye])

    def test_var_olan_kayit_guncellenir(self):
        self.depo.add(self.hikaye)
        self.depo.add(self.beceri)
        yeni_hikaye = StoryAchievement("h1", "p1", "g1", 25, "İlk Bölüm", 50)

        self.depo.update(yeni_hikaye)

        self.assertIs(self.depo.get_by_id("h1"), yeni_hikaye)
        self.assertEqual(self.depo.list_all(), [yeni_hikaye, self.beceri])

    def test_bulunamayan_kayit_hata_verir(self):
        with self.assertRaises(AchievementNotFoundError):
            self.depo.get_by_id("h1")

    def test_guncelleme_eksik_kaydi_eklemez(self):
        self.depo.add(self.beceri)

        with self.assertRaises(AchievementNotFoundError):
            self.depo.update(self.hikaye)

        self.assertEqual(self.depo.list_all(), [self.beceri])

    def test_silinen_kayit_filtrelerden_de_kalkar(self):
        self.depo.add(self.hikaye)
        self.depo.add(self.beceri)

        silinen = self.depo.delete("h1")

        self.assertIs(silinen, self.hikaye)
        self.assertEqual(self.depo.list_all(), [self.beceri])
        self.assertEqual(self.depo.filter_by_player("p1"), [self.beceri])
        self.assertEqual(self.depo.filter_by_game("g1"), [])
        with self.assertRaises(AchievementNotFoundError):
            self.depo.delete("h1")

    def test_oyuncuya_gore_filtreleme(self):
        for basarim in (self.hikaye, self.beceri, self.sosyal):
            self.depo.add(basarim)

        self.assertEqual(self.depo.filter_by_player("p1"), [self.hikaye, self.beceri])
        self.assertEqual(self.depo.filter_by_player("p2"), [self.sosyal])
        self.assertEqual(self.depo.filter_by_player("p3"), [])

    def test_oyuna_gore_filtreleme(self):
        for basarim in (self.hikaye, self.beceri, self.sosyal):
            self.depo.add(basarim)

        self.assertEqual(self.depo.filter_by_game("g1"), [self.hikaye, self.sosyal])
        self.assertEqual(self.depo.filter_by_game("g2"), [self.beceri])
        self.assertEqual(self.depo.filter_by_game("g3"), [])

    def test_listeyi_duzenlemek_kayitlari_silmez(self):
        self.depo.add(self.hikaye)

        self.depo.list_all().clear()
        self.depo.filter_by_player("p1").clear()

        self.assertIs(self.depo.get_by_id("h1"), self.hikaye)

    def test_gecersiz_nesne_kaydedilemez(self):
        for islem in (self.depo.add, self.depo.update):
            with self.subTest(islem=islem.__name__):
                with self.assertRaises(InvalidAchievementRecordError):
                    islem({"achievement_id": "h1"})

        self.assertEqual(self.depo.list_all(), [])

    def test_arama_ve_silmede_gecersiz_kimlik_reddedilir(self):
        islemler = (
            self.depo.get_by_id,
            self.depo.delete,
            self.depo.filter_by_player,
            self.depo.filter_by_game,
        )
        for islem in islemler:
            for kimlik in ("", " \t", 1, []):
                with self.subTest(islem=islem.__name__, kimlik=kimlik):
                    with self.assertRaises(InvalidAchievementIdError):
                        islem(kimlik)


class BasarimServisiTestleri(unittest.TestCase):
    def setUp(self):
        self.depo = AchievementRepository()
        self.servis = AchievementService(self.depo)
        self.hikaye = StoryAchievement("h1", "p1", "g1", 20, "İlk Bölüm")
        self.tamamlanan_bolum = {"chapter_name": "İlk Bölüm", "completion_percent": 100}

    def test_eklenen_basarim_depoda_kilitli_baslar(self):
        self.assertIs(self.servis.add_achievement(self.hikaye), self.hikaye)

        self.assertIs(self.depo.get_by_id("h1"), self.hikaye)
        self.assertIs(self.hikaye.status, AchievementStatus.LOCKED)

    def test_ayni_kimlikli_basarim_servisten_de_eklenemez(self):
        self.servis.add_achievement(self.hikaye)
        baska_basarim = SkillAchievement("h1", "p1", "g1", 30, 100)

        with self.assertRaises(DuplicateAchievementError):
            self.servis.add_achievement(baska_basarim)

        self.assertIs(self.depo.get_by_id("h1"), self.hikaye)

    def test_depo_verilmezse_servis_kendi_deposunu_acar(self):
        yeni_servis = AchievementService()
        yeni_servis.add_achievement(self.hikaye)

        self.assertIs(yeni_servis.start_progress("h1"), self.hikaye)
        self.assertEqual(self.depo.list_all(), [])

    def test_kilitli_basarimda_ilerleme_baslatilabilir(self):
        self.servis.add_achievement(self.hikaye)

        self.assertIs(self.servis.start_progress("h1"), self.hikaye)
        self.assertIs(self.hikaye.status, AchievementStatus.IN_PROGRESS)
        self.assertEqual(self.servis.calculate_total_points("p1"), 0)

    def test_kilitli_basarim_kosulu_saglandiginda_bile_dogrudan_acilamaz(self):
        self.servis.add_achievement(self.hikaye)

        with self.assertRaises(InvalidAchievementStateError):
            self.servis.unlock_achievement("h1", self.tamamlanan_bolum)

        self.assertIs(self.hikaye.status, AchievementStatus.LOCKED)

    def test_kosul_saglanmadiginda_basarim_ilerlemede_kalir(self):
        self.servis.add_achievement(self.hikaye)
        self.servis.start_progress("h1")

        with self.assertRaises(AchievementConditionNotMetError):
            self.servis.unlock_achievement("h1", {"chapter_name": "İlk Bölüm"})

        self.assertIs(self.hikaye.status, AchievementStatus.IN_PROGRESS)
        self.assertEqual(self.servis.calculate_total_points("p1"), 0)

    def test_sozluk_olmayan_basarim_bilgisi_reddedilir(self):
        self.servis.add_achievement(self.hikaye)
        self.servis.start_progress("h1")

        with self.assertRaises(InvalidAchievementRuleError):
            self.servis.unlock_achievement("h1", ["İlk Bölüm", 100])

        self.assertIs(self.hikaye.status, AchievementStatus.IN_PROGRESS)

    def test_basarim_ikinci_kez_acilinca_puani_artmaz(self):
        self.servis.add_achievement(self.hikaye)
        self.servis.start_progress("h1")

        acilan = self.servis.unlock_achievement("h1", self.tamamlanan_bolum)
        self.assertIs(acilan, self.hikaye)
        self.assertIs(acilan.status, AchievementStatus.UNLOCKED)

        with self.assertRaises(AchievementAlreadyUnlockedError):
            self.servis.unlock_achievement("h1", {})

        self.assertEqual(self.servis.calculate_total_points("p1"), 20)

    def test_acilmamis_basarim_geri_alinamaz(self):
        self.servis.add_achievement(self.hikaye)

        for durum in (AchievementStatus.LOCKED, AchievementStatus.IN_PROGRESS):
            with self.subTest(durum=durum):
                self.assertIs(self.hikaye.status, durum)
                with self.assertRaises(InvalidAchievementStateError):
                    self.servis.revoke_achievement("h1")
                self.assertIs(self.hikaye.status, durum)
            if durum is AchievementStatus.LOCKED:
                self.servis.start_progress("h1")

    def test_actigi_uc_turun_puanini_oyuncuya_gore_toplar(self):
        beceri = SkillAchievement("b1", "p1", "g2", 30, 100, 1.5)
        sosyal = SocialAchievement("s1", "p1", "g1", 15, 3)
        baska_oyuncunun_basarimi = SocialAchievement("s2", "p2", "g1", 10, 2)
        durumlar = (
            (self.hikaye, self.tamamlanan_bolum),
            (beceri, {"score": 100}),
            (sosyal, {"friend_count": 3}),
            (baska_oyuncunun_basarimi, {"friend_count": 2}),
        )
        for basarim, baglam in durumlar:
            self.servis.add_achievement(basarim)
            self.servis.start_progress(basarim.achievement_id)
            self.servis.unlock_achievement(basarim.achievement_id, baglam)

        self.assertEqual(self.servis.calculate_total_points("p1"), 80)
        self.assertEqual(self.servis.calculate_total_points("p2"), 10)
        self.assertEqual(self.servis.calculate_total_points("p3"), 0)

        geri_alinan = self.servis.revoke_achievement("b1")
        self.assertIs(geri_alinan, beceri)
        self.assertIs(geri_alinan.status, AchievementStatus.REVOKED)
        self.assertEqual(self.servis.calculate_total_points("p1"), 35)
        self.assertEqual(self.servis.calculate_total_points("p2"), 10)
        with self.assertRaises(InvalidAchievementStateError):
            self.servis.unlock_achievement("b1", {"score": 100})

    def test_kayitli_olmayan_basarim_uzerinde_islem_yapilamaz(self):
        with self.assertRaises(AchievementNotFoundError):
            self.servis.start_progress("yok")
        with self.assertRaises(AchievementNotFoundError):
            self.servis.unlock_achievement("yok", {})
        with self.assertRaises(AchievementNotFoundError):
            self.servis.revoke_achievement("yok")


class ArkadaslikTestleri(unittest.TestCase):
    def setUp(self):
        self.depo = AchievementRepository()
        self.servis = AchievementService(self.depo)

    def test_arkadaslik_iki_tarafa_da_eklenir(self):
        self.servis.add_friend("p1", "p2")

        self.assertEqual(self.servis.list_friends("p1"), ["p2"])
        self.assertEqual(self.servis.list_friends("p2"), ["p1"])
        self.assertEqual(self.depo.list_friends("p2"), ["p1"])
        self.assertEqual(self.servis.list_friends("p3"), [])

    def test_ayni_arkadaslik_ters_sirayla_da_tekrarlanamaz(self):
        self.servis.add_friend("p1", "p2")

        for oyuncu, arkadas in (("p1", "p2"), ("p2", "p1")):
            with self.subTest(oyuncu=oyuncu, arkadas=arkadas):
                with self.assertRaises(DuplicateFriendshipError):
                    self.servis.add_friend(oyuncu, arkadas)

        self.assertEqual(self.servis.list_friends("p1"), ["p2"])
        self.assertEqual(self.servis.list_friends("p2"), ["p1"])

    def test_oyuncu_kendisini_arkadas_olarak_ekleyemez(self):
        with self.assertRaises(SelfFriendshipError):
            self.servis.add_friend("p1", "p1")

        self.assertEqual(self.depo.list_friends("p1"), [])

    def test_gecersiz_kimlikler_reddedilir(self):
        for islem in (self.servis.add_friend, self.servis.remove_friend):
            for oyuncu, arkadas in (("", "p2"), ("p1", "  "), ("p1", None)):
                with self.subTest(islem=islem.__name__, oyuncu=oyuncu, arkadas=arkadas):
                    with self.assertRaises(InvalidAchievementIdError):
                        islem(oyuncu, arkadas)

        self.assertEqual(self.servis.list_friends("p1"), [])

    def test_arkadaslik_iki_taraftan_silinir_ve_yeniden_eklenebilir(self):
        self.servis.add_friend("p1", "p2")
        self.servis.add_friend("p1", "p3")

        self.servis.remove_friend("p2", "p1")

        self.assertEqual(self.servis.list_friends("p1"), ["p3"])
        self.assertEqual(self.servis.list_friends("p2"), [])
        self.assertEqual(self.servis.list_friends("p3"), ["p1"])
        with self.assertRaises(FriendshipNotFoundError):
            self.servis.remove_friend("p1", "p2")

        self.servis.add_friend("p2", "p1")
        self.assertEqual(self.servis.list_friends("p1"), ["p2", "p3"])

    def test_arkadas_listesi_sirali_ve_bagimsizdir(self):
        self.servis.add_friend("p1", "p4")
        self.servis.add_friend("p1", "p2")
        self.servis.add_friend("p1", "p3")
        arkadaslar = self.servis.list_friends("p1")

        self.assertEqual(arkadaslar, ["p2", "p3", "p4"])
        arkadaslar.clear()
        self.assertEqual(self.servis.list_friends("p1"), ["p2", "p3", "p4"])

    def test_sosyal_basarim_kayitli_arkadas_sayisini_kullanir(self):
        basarim = SocialAchievement("s1", "p1", "g1", 10, 2, 1)
        self.servis.add_achievement(basarim)
        self.servis.start_progress("s1")
        self.servis.add_friend("p1", "p2")
        baglam = {"coop_sessions": 1}

        with self.assertRaises(AchievementConditionNotMetError):
            self.servis.unlock_achievement("s1", baglam)

        self.servis.add_friend("p3", "p1")
        self.assertIs(self.servis.unlock_achievement("s1", baglam), basarim)
        self.assertIs(basarim.status, AchievementStatus.UNLOCKED)
        self.assertEqual(baglam, {"coop_sessions": 1})


class LiderlikTablosuTestleri(unittest.TestCase):
    def setUp(self):
        self.servis = AchievementService()

    def _beceri_basarimi_ac(self, kimlik, oyuncu, puan, carpan=1):
        basarim = SkillAchievement(kimlik, oyuncu, "g1", puan, 100, carpan)
        self.servis.add_achievement(basarim)
        self.servis.start_progress(kimlik)
        self.servis.unlock_achievement(kimlik, {"score": 100})
        return basarim

    def test_puan_yoksa_liderlik_tablosu_bos_kalir(self):
        self.assertEqual(self.servis.get_leaderboard(), [])

        self.servis.add_achievement(SkillAchievement("b1", "p1", "g1", 25, 100))
        self.servis.start_progress("b1")
        self._beceri_basarimi_ac("b2", "p2", 1, 0.5)
        self.servis.add_friend("p3", "p4")

        self.assertEqual(self.servis.get_leaderboard(), [])
        self.assertEqual(self.servis.get_top_players(), [])

    def test_tablo_puani_toplar_ve_esitlikte_kimlige_gore_siralar(self):
        self._beceri_basarimi_ac("b1", "p3", 35)
        self._beceri_basarimi_ac("b2", "p2", 20, 2)
        self._beceri_basarimi_ac("b3", "p1", 10)
        self._beceri_basarimi_ac("b4", "p1", 25)

        self.assertEqual(self.servis.get_leaderboard(), [("p2", 40), ("p1", 35), ("p3", 35)])

    def test_geri_alinan_basarim_tabloyu_gunceller(self):
        self._beceri_basarimi_ac("b1", "p1", 50)
        self._beceri_basarimi_ac("b2", "p2", 40)
        self._beceri_basarimi_ac("b3", "p1", 20)

        self.servis.revoke_achievement("b1")

        self.assertEqual(self.servis.get_leaderboard(), [("p2", 40), ("p1", 20)])
        self.servis.revoke_achievement("b3")
        self.assertEqual(self.servis.get_leaderboard(), [("p2", 40)])

    def test_ilk_uc_ve_ozel_sinirlar(self):
        for sira in range(1, 5):
            self._beceri_basarimi_ac(f"b{sira}", f"p{sira}", sira * 10)

        ilk_uc = [("p4", 40), ("p3", 30), ("p2", 20)]
        self.assertEqual(self.servis.get_top_players(), ilk_uc)
        self.assertEqual(self.servis.get_top_players(1), ilk_uc[:1])
        self.assertEqual(self.servis.get_top_players(0), [])
        self.assertEqual(self.servis.get_top_players(10), ilk_uc + [("p1", 10)])

    def test_gecersiz_oyuncu_siniri_reddedilir(self):
        for sinir in (-1, True, 1.5, "3"):
            with self.subTest(sinir=sinir):
                with self.assertRaises(InvalidAchievementRuleError):
                    self.servis.get_top_players(sinir)

    def test_tablo_satiri_okunabilir_bicimde_yazilir(self):
        satir = AchievementBase.format_leaderboard_row(2, "p3", 35)

        self.assertEqual(satir, "2. p3 | 35 puan")


class OturumSonuBasarimTestleri(unittest.TestCase):
    def setUp(self):
        self.servis = AchievementService()
        self.hikaye = StoryAchievement("h1", "p1", "g1", 20, "İlk Bölüm")
        self.beceri = SkillAchievement("b1", "p1", "g1", 30, 100, 1.5)
        self.sosyal = SocialAchievement("s1", "p1", "g1", 15, 2, 1)
        for basarim in (self.hikaye, self.beceri, self.sosyal):
            self.servis.add_achievement(basarim)
            self.servis.start_progress(basarim.achievement_id)

    def test_uc_parametreli_cagri_sureyi_ve_arkadas_kosulunu_isler(self):
        sadece_arkadas = SocialAchievement("s2", "p1", "g1", 10, 1)
        self.servis.add_achievement(sadece_arkadas)
        self.servis.start_progress("s2")
        self.servis.add_friend("p1", "p2")

        acilanlar = self.servis.update_progress_from_session("p1", "g1", 15)

        self.assertEqual(acilanlar, [sadece_arkadas])
        self.assertEqual(self.servis.get_played_minutes("p1", "g1"), 15)
        self.assertEqual(self.servis.calculate_total_points("p1"), 10)
        for basarim in (self.hikaye, self.beceri, self.sosyal):
            self.assertIs(basarim.status, AchievementStatus.IN_PROGRESS)

    def test_bolum_ilerlemesi_kaydedilir_ve_geriye_gitmez(self):
        for yuzde in (70, 45):
            acilanlar = self.servis.update_progress_from_session(
                "p1", "g1", 10,
                context={"chapter_name": "İlk Bölüm", "completion_percent": yuzde},
            )
            self.assertEqual(acilanlar, [])
            self.assertEqual(self.hikaye.completion_percent, 70)

        self.assertEqual(self.servis.get_played_minutes("p1", "g1"), 20)
        self.assertIs(self.hikaye.status, AchievementStatus.IN_PROGRESS)

    def test_baska_bolumun_sonucu_hikaye_basarimini_degistirmez(self):
        acilanlar = self.servis.update_progress_from_session(
            "p1", "g1", 20,
            context={"chapter_name": "Başka Bölüm", "completion_percent": 100},
        )

        self.assertEqual(acilanlar, [])
        self.assertEqual(self.hikaye.completion_percent, 0)

    def test_uygun_oturum_uc_basarimi_da_acar(self):
        self.servis.add_friend("p1", "p2")
        self.servis.add_friend("p1", "p3")
        baglam = {
            "chapter_name": "İlk Bölüm",
            "completion_percent": 100,
            "score": 110,
            "coop_sessions": 1,
        }

        acilanlar = self.servis.update_progress_from_session("p1", "g1", 30, context=baglam)

        self.assertEqual(acilanlar, [self.hikaye, self.beceri, self.sosyal])
        self.assertEqual(self.hikaye.completion_percent, 100)
        self.assertEqual(self.servis.get_leaderboard(), [("p1", 80)])
        self.assertEqual(self.servis.update_progress_from_session("p1", "g1", 5, context=baglam), [])
        self.assertEqual(self.servis.calculate_total_points("p1"), 80)
        self.assertEqual(self.servis.get_played_minutes("p1", "g1"), 35)

    def test_sosyal_basarim_arkadas_sayisini_depodan_alir(self):
        baglam = {"friend_count": 10, "coop_sessions": 1}
        self.servis.add_friend("p1", "p2")

        acilanlar = self.servis.update_progress_from_session("p1", "g1", 15, context=baglam)

        self.assertEqual(acilanlar, [])
        self.assertIs(self.sosyal.status, AchievementStatus.IN_PROGRESS)
        self.assertEqual(baglam, {"friend_count": 10, "coop_sessions": 1})

    def test_yalnizca_oyuncu_ve_oyunla_eslesen_ilerlemedeki_kayitlar_degisebilir(self):
        diger_oyuncu = StoryAchievement("h2", "p2", "g1", 20, "İlk Bölüm")
        diger_oyun = StoryAchievement("h3", "p1", "g2", 20, "İlk Bölüm")
        kilitli = StoryAchievement("h4", "p1", "g1", 20, "İlk Bölüm")
        for basarim in (diger_oyuncu, diger_oyun, kilitli):
            self.servis.add_achievement(basarim)
        self.servis.start_progress("h2")
        self.servis.start_progress("h3")

        acilanlar = self.servis.update_progress_from_session(
            "p1", "g1", 10,
            context={"chapter_name": "İlk Bölüm", "completion_percent": 100},
        )

        self.assertEqual(acilanlar, [self.hikaye])
        self.assertEqual(diger_oyuncu.completion_percent, 0)
        self.assertEqual(diger_oyun.completion_percent, 0)
        self.assertIs(kilitli.status, AchievementStatus.LOCKED)
        self.assertEqual(kilitli.completion_percent, 0)
        self.assertEqual(self.servis.get_played_minutes("p2", "g1"), 0)
        self.assertEqual(self.servis.get_played_minutes("p1", "g2"), 0)

    def test_ayni_oturum_kimligi_sureyi_ikinci_kez_eklemez(self):
        baglam = {"score": 120}

        ilk_sonuc = self.servis.update_progress_from_session(
            "p1", "g1", 20, context=baglam, session_id="oturum-1",
        )
        tekrar_sonucu = self.servis.update_progress_from_session(
            "p1", "g1", 20, context=baglam, session_id="oturum-1",
        )

        self.assertEqual(ilk_sonuc, [self.beceri])
        self.assertEqual(tekrar_sonucu, [])
        self.assertEqual(self.servis.get_played_minutes("p1", "g1"), 20)
        self.assertEqual(self.servis.calculate_total_points("p1"), 45)

        self.servis.update_progress_from_session("p1", "g1", 20, session_id="oturum-2")
        self.assertEqual(self.servis.get_played_minutes("p1", "g1"), 40)

    def test_gecersiz_oturum_verisi_ilerlemeyi_degistirmez(self):
        for gecersiz_sure in (-1, True, 2.5, "5"):
            with self.subTest(sure=gecersiz_sure):
                with self.assertRaises(InvalidAchievementRuleError):
                    self.servis.update_progress_from_session("p1", "g1", gecersiz_sure)
        with self.assertRaises(InvalidAchievementIdError):
            self.servis.update_progress_from_session("p1", "g1", 5, session_id="  ")
        with self.assertRaises(InvalidAchievementRuleError):
            self.servis.update_progress_from_session("p1", "g1", 5, context=["score", 120])

        self.assertEqual(self.servis.get_played_minutes("p1", "g1"), 0)
        self.assertEqual(self.servis.calculate_total_points("p1"), 0)

    def test_geri_alinan_basarim_sonraki_oturumda_yeniden_acilmaz(self):
        self.servis.unlock_achievement("b1", {"score": 120})
        self.servis.revoke_achievement("b1")

        acilanlar = self.servis.update_progress_from_session("p1", "g1", 5, context={"score": 120})

        self.assertEqual(acilanlar, [])
        self.assertIs(self.beceri.status, AchievementStatus.REVOKED)
        self.assertEqual(self.servis.calculate_total_points("p1"), 0)


class BasarimKaydiTestleri(unittest.TestCase):
    def setUp(self):
        self.kayit = {
            "achievement_id": "h1",
            "player_id": "p1",
            "game_id": "g1",
            "points": 20,
            "chapter_name": "İlk Bölüm",
        }

    def test_sozlukten_yeni_basarim_olusturulabilir(self):
        hikaye = StoryAchievement.from_dict(self.kayit)

        self.assertIsInstance(hikaye, StoryAchievement)
        self.assertEqual(hikaye.chapter_name, "İlk Bölüm")
        self.assertEqual(hikaye.completion_percent, 0)
        self.assertIs(hikaye.status, AchievementStatus.LOCKED)
        self.assertNotIn("status", self.kayit)

    def test_tum_alt_siniflar_json_uzerinden_geri_yuklenebilir(self):
        basarimlar = (
            StoryAchievement("h1", "p1", "g1", 20, "İlk Bölüm", 100),
            SkillAchievement("b1", "p1", "g1", 30, 100, 1.5),
            SocialAchievement("s1", "p2", "g1", 15, 2, 1),
        )
        for basarim in basarimlar:
            with self.subTest(tur=type(basarim).__name__):
                basarim.status = AchievementStatus.IN_PROGRESS
                basarim.status = AchievementStatus.UNLOCKED
                kayit = json.loads(json.dumps(basarim.to_dict(), ensure_ascii=False))

                kopya = type(basarim).from_dict(kayit)

                self.assertIsNot(kopya, basarim)
                self.assertIs(type(kopya), type(basarim))
                self.assertEqual(kopya.to_dict(), kayit)
                self.assertIs(kopya.status, AchievementStatus.UNLOCKED)
                self.assertEqual(kopya.calculate_awarded_points(), basarim.calculate_awarded_points())

    def test_geri_alinmis_kaydin_durumu_korunur(self):
        hikaye = StoryAchievement.from_dict({**self.kayit, "status": "revoked"})

        self.assertIs(hikaye.status, AchievementStatus.REVOKED)
        self.assertEqual(hikaye.calculate_awarded_points(), 0)
        with self.assertRaises(InvalidAchievementStateError):
            hikaye.status = AchievementStatus.UNLOCKED

    def test_sozluk_yuklenirken_dogrulamalar_kullanilir(self):
        with self.assertRaises(InvalidAchievementPointsError):
            StoryAchievement.from_dict({**self.kayit, "points": 0})
        with self.assertRaises(InvalidAchievementRuleError):
            StoryAchievement.from_dict({**self.kayit, "completion_percent": 101})
        with self.assertRaises(InvalidAchievementStateError):
            StoryAchievement.from_dict({**self.kayit, "status": "silindi"})
        with self.assertRaises(InvalidAchievementRecordError):
            StoryAchievement.from_dict({"points": 20})
        with self.assertRaises(InvalidAchievementRecordError):
            StoryAchievement.from_dict([])

    def test_kayit_durumu_yuklenirken_girdi_degistirilmez(self):
        kayit = {**self.kayit, "status": "in_progress"}
        hikaye = StoryAchievement.from_dict(kayit)

        self.assertIs(hikaye.status, AchievementStatus.IN_PROGRESS)
        self.assertEqual(kayit, {**self.kayit, "status": "in_progress"})

    def test_puan_seviyelerinden_bagimsiz_bir_sozluk_alinir(self):
        seviyeler = AchievementBase.get_point_tiers()
        self.assertEqual(seviyeler, {"Bronz": 1, "Gümüş": 50, "Altın": 100})

        seviyeler.clear()

        self.assertEqual(SocialAchievement.get_point_tiers()["Altın"], 100)
