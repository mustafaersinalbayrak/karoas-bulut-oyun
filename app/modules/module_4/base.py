from abc import ABC, abstractmethod
from enum import Enum

from .exceptions import (
    AchievementAlreadyUnlockedError,
    InvalidAchievementIdError,
    InvalidAchievementPointsError,
    InvalidAchievementRecordError,
    InvalidAchievementStateError,
)


class AchievementStatus(Enum):
    LOCKED = "locked"
    IN_PROGRESS = "in_progress"
    UNLOCKED = "unlocked"
    REVOKED = "revoked"


_SONRAKI_DURUM = {
    AchievementStatus.LOCKED: AchievementStatus.IN_PROGRESS,
    AchievementStatus.IN_PROGRESS: AchievementStatus.UNLOCKED,
    AchievementStatus.UNLOCKED: AchievementStatus.REVOKED,
}


class AchievementBase(ABC):
    _PUAN_SEVIYELERI = {"Bronz": 1, "Gümüş": 50, "Altın": 100}

    def __init__(
        self, achievement_id: str, player_id: str, game_id: str, points: int
    ) -> None:
        self._basarim_kimligi = self.validate_id(achievement_id, "Başarım")
        self._oyuncu_kimligi = self.validate_id(player_id, "Oyuncu")
        self._oyun_kimligi = self.validate_id(game_id, "Oyun")
        self.points = points
        self._durum = AchievementStatus.LOCKED

    @property
    def achievement_id(self) -> str:
        return self._basarim_kimligi

    @property
    def player_id(self) -> str:
        return self._oyuncu_kimligi

    @property
    def game_id(self) -> str:
        return self._oyun_kimligi

    @property
    def points(self) -> int:
        return self._puan

    @points.setter
    def points(self, yeni_puan: int) -> None:
        self.validate_points(yeni_puan)
        self._puan = yeni_puan

    @property
    def status(self) -> AchievementStatus:
        return self._durum

    @status.setter
    def status(self, yeni_durum: AchievementStatus) -> None:
        self.validate_status_transition(yeni_durum)
        self._durum = yeni_durum

    def validate_status_transition(self, yeni_durum: AchievementStatus) -> None:
        if not isinstance(yeni_durum, AchievementStatus):
            raise InvalidAchievementStateError("Geçerli bir başarım durumu seçilmeli.")

        onceki_durum = self._durum
        if onceki_durum is yeni_durum is AchievementStatus.UNLOCKED:
            raise AchievementAlreadyUnlockedError("Bu başarım zaten açılmış.")

        if _SONRAKI_DURUM.get(onceki_durum) is not yeni_durum:
            raise InvalidAchievementStateError(
                f"{onceki_durum.value} durumundan {yeni_durum.value} durumuna geçilemez."
            )

    @staticmethod
    def validate_id(kimlik: str, alan: str) -> str:
        if not isinstance(kimlik, str) or not kimlik.strip():
            raise InvalidAchievementIdError(f"{alan} kimliği boş olmayan metin olmalı.")
        return kimlik

    @staticmethod
    def validate_points(points: int) -> None:
        tam_sayi_mi = isinstance(points, int) and not isinstance(points, bool)
        if not tam_sayi_mi or points <= 0:
            raise InvalidAchievementPointsError("Başarım puanı pozitif bir tam sayı olmalı.")

    @classmethod
    def get_point_tiers(cls) -> dict[str, int]:
        return cls._PUAN_SEVIYELERI.copy()

    @classmethod
    def from_dict(cls, data: dict) -> "AchievementBase":
        if not isinstance(data, dict):
            raise InvalidAchievementRecordError("Başarım kaydı sözlük olarak verilmeli.")

        alanlar = data.copy()
        kayitli_durum = alanlar.pop("status", AchievementStatus.LOCKED)
        try:
            durum = AchievementStatus(kayitli_durum)
        except ValueError as hata:
            raise InvalidAchievementStateError("Kayıtlı başarım durumu geçersiz.") from hata

        try:
            basarim = cls(**alanlar)
        except TypeError as hata:
            raise InvalidAchievementRecordError("Başarım kaydının alanları sınıfla uyuşmuyor.") from hata

        # Yükleme, kayıtlı durumu geri getirir.
        basarim._durum = durum
        return basarim

    def to_dict(self) -> dict:
        return {
            "achievement_id": self.achievement_id,
            "player_id": self.player_id,
            "game_id": self.game_id,
            "points": self.points,
            "status": self.status.value,
        }

    @abstractmethod
    def check_unlock_condition(self, context: dict) -> bool:
        raise NotImplementedError

    @staticmethod
    def format_leaderboard_row(rank: int, player_id: str, total_points: int) -> str:
        return f"{rank}. {player_id} | {total_points} puan"

    def update_progress_from_context(self, context: dict) -> None:
        pass

    @abstractmethod
    def calculate_awarded_points(self) -> int:
        raise NotImplementedError
