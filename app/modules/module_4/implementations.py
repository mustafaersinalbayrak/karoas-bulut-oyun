from fractions import Fraction

from .base import AchievementBase, AchievementStatus
from .exceptions import AchievementConditionNotMetError, InvalidAchievementRuleError
from .repository import AchievementRepository


def _tam_sayi_en_az(deger: object, alt_sinir: int) -> bool:
    return isinstance(deger, int) and not isinstance(deger, bool) and deger >= alt_sinir


class StoryAchievement(AchievementBase):
    def __init__(
        self,
        achievement_id: str,
        player_id: str,
        game_id: str,
        points: int,
        chapter_name: str,
        completion_percent: int | float = 0,
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points)
        self.chapter_name = chapter_name
        self.completion_percent = completion_percent

    @property
    def chapter_name(self) -> str:
        return self._bolum_adi

    @chapter_name.setter
    def chapter_name(self, bolum_adi: str) -> None:
        if not isinstance(bolum_adi, str) or not bolum_adi.strip():
            raise InvalidAchievementRuleError("Bölüm adı boş olamaz.")
        self._bolum_adi = bolum_adi.strip()

    @property
    def completion_percent(self) -> int | float:
        return self._tamamlanma_yuzdesi

    @completion_percent.setter
    def completion_percent(self, yuzde: int | float) -> None:
        if not self._yuzde_gecerli_mi(yuzde):
            raise InvalidAchievementRuleError("Tamamlanma yüzdesi 0 ile 100 arasında olmalı.")
        self._tamamlanma_yuzdesi = yuzde

    @staticmethod
    def _yuzde_gecerli_mi(yuzde: object) -> bool:
        return isinstance(yuzde, (int, float)) and not isinstance(yuzde, bool) and 0 <= yuzde <= 100

    def check_unlock_condition(self, context: dict) -> bool:
        bolum_adi = context.get("chapter_name")
        if not isinstance(bolum_adi, str) or bolum_adi.strip() != self.chapter_name:
            return False
        yuzde = context.get("completion_percent", self.completion_percent)
        return self._yuzde_gecerli_mi(yuzde) and yuzde == 100

    def calculate_awarded_points(self) -> int:
        return self.points if self.status is AchievementStatus.UNLOCKED else 0


class SkillAchievement(AchievementBase):
    def __init__(
        self,
        achievement_id: str,
        player_id: str,
        game_id: str,
        points: int,
        target_score: int,
        difficulty_multiplier: int | float = 1.0,
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points)
        self.target_score = target_score
        self.difficulty_multiplier = difficulty_multiplier

    @property
    def target_score(self) -> int:
        return self._hedef_skor

    @target_score.setter
    def target_score(self, hedef_skor: int) -> None:
        if not _tam_sayi_en_az(hedef_skor, 1):
            raise InvalidAchievementRuleError("Hedef skor pozitif bir tam sayı olmalı.")
        self._hedef_skor = hedef_skor

    @property
    def difficulty_multiplier(self) -> int | float:
        return self._zorluk_carpani

    @difficulty_multiplier.setter
    def difficulty_multiplier(self, carpan: int | float) -> None:
        if (
            isinstance(carpan, bool)
            or not isinstance(carpan, (int, float))
            or not 0 < carpan < float("inf")
        ):
            raise InvalidAchievementRuleError("Zorluk çarpanı pozitif ve sonlu olmalı.")
        self._zorluk_carpani = carpan

    def check_unlock_condition(self, context: dict) -> bool:
        return _tam_sayi_en_az(context.get("score"), self.target_score)

    def calculate_awarded_points(self) -> int:
        if self.status is not AchievementStatus.UNLOCKED:
            return 0
        carpan = self.difficulty_multiplier
        if isinstance(carpan, float):
            return int(self.points * Fraction(str(carpan)))
        return self.points * carpan


class SocialAchievement(AchievementBase):
    def __init__(
        self,
        achievement_id: str,
        player_id: str,
        game_id: str,
        points: int,
        required_friends: int,
        coop_sessions: int = 0,
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points)
        self.required_friends = required_friends
        self.coop_sessions = coop_sessions

    @property
    def required_friends(self) -> int:
        return self._gereken_arkadas_sayisi

    @required_friends.setter
    def required_friends(self, arkadas_sayisi: int) -> None:
        if not _tam_sayi_en_az(arkadas_sayisi, 1):
            raise InvalidAchievementRuleError("Gereken arkadaş sayısı pozitif bir tam sayı olmalı.")
        self._gereken_arkadas_sayisi = arkadas_sayisi

    @property
    def coop_sessions(self) -> int:
        return self._gereken_ortak_oturum_sayisi

    @coop_sessions.setter
    def coop_sessions(self, oturum_sayisi: int) -> None:
        if not _tam_sayi_en_az(oturum_sayisi, 0):
            raise InvalidAchievementRuleError("Ortak oturum sayısı sıfır veya pozitif olmalı.")
        self._gereken_ortak_oturum_sayisi = oturum_sayisi

    def check_unlock_condition(self, context: dict) -> bool:
        arkadas_sayisi = context.get("friend_count")
        ortak_oturum_sayisi = context.get("coop_sessions", 0)
        return _tam_sayi_en_az(arkadas_sayisi, self.required_friends) and _tam_sayi_en_az(
            ortak_oturum_sayisi, self.coop_sessions
        )

    def calculate_awarded_points(self) -> int:
        return self.points if self.status is AchievementStatus.UNLOCKED else 0


class AchievementService:
    def __init__(self, repository: AchievementRepository | None = None) -> None:
        self._depo = AchievementRepository() if repository is None else repository

    def add_achievement(self, achievement: AchievementBase) -> AchievementBase:
        self._depo.add(achievement)
        return achievement

    def start_progress(self, achievement_id: str) -> AchievementBase:
        basarim = self._depo.get_by_id(achievement_id)
        basarim.status = AchievementStatus.IN_PROGRESS
        return basarim

    def unlock_achievement(self, achievement_id: str, context: dict) -> AchievementBase:
        basarim = self._depo.get_by_id(achievement_id)
        basarim.validate_status_transition(AchievementStatus.UNLOCKED)
        if not isinstance(context, dict):
            raise InvalidAchievementRuleError("Başarım bilgileri sözlük olarak verilmeli.")
        baglam = context
        if isinstance(basarim, SocialAchievement) and "friend_count" not in context:
            arkadas_sayisi = len(self.list_friends(basarim.player_id))
            baglam = {**context, "friend_count": arkadas_sayisi}
        if not basarim.check_unlock_condition(baglam):
            raise AchievementConditionNotMetError(f"{achievement_id} için açılma koşulu sağlanmadı.")
        basarim.status = AchievementStatus.UNLOCKED
        return basarim

    def revoke_achievement(self, achievement_id: str) -> AchievementBase:
        basarim = self._depo.get_by_id(achievement_id)
        basarim.status = AchievementStatus.REVOKED
        return basarim

    def calculate_total_points(self, player_id: str) -> int:
        return sum(
            basarim.calculate_awarded_points()
            for basarim in self._depo.filter_by_player(player_id)
            if basarim.status is AchievementStatus.UNLOCKED
        )

    def add_friend(self, player_id: str, friend_id: str) -> None:
        self._depo.add_friend(player_id, friend_id)

    def remove_friend(self, player_id: str, friend_id: str) -> None:
        self._depo.remove_friend(player_id, friend_id)

    def list_friends(self, player_id: str) -> list[str]:
        return self._depo.list_friends(player_id)

    # Her kayıt oyuncu kimliği ve toplam puandan oluşur.
    def get_leaderboard(self) -> list[tuple[str, int]]:
        oyuncu_puanlari: dict[str, int] = {}
        for basarim in self._depo.list_all():
            if basarim.status is AchievementStatus.UNLOCKED:
                oyuncu = basarim.player_id
                puan = basarim.calculate_awarded_points()
                oyuncu_puanlari[oyuncu] = oyuncu_puanlari.get(oyuncu, 0) + puan

        tablo = [(oyuncu, puan) for oyuncu, puan in oyuncu_puanlari.items() if puan > 0]
        tablo.sort(key=lambda satir: (-satir[1], satir[0]))
        return tablo

    def get_top_players(self, limit: int = 3) -> list[tuple[str, int]]:
        if not _tam_sayi_en_az(limit, 0):
            raise InvalidAchievementRuleError("Oyuncu sınırı sıfır veya pozitif tam sayı olmalı.")
        return self.get_leaderboard()[:limit]
