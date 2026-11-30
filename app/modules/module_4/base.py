from abc import ABC, abstractmethod
from enum import Enum

from .exceptions import InvalidAchievementPointsError


class AchievementStatus(Enum):
    LOCKED = "locked"
    IN_PROGRESS = "in_progress"
    UNLOCKED = "unlocked"
    REVOKED = "revoked"


class AchievementBase(ABC):
    def __init__(
        self, achievement_id: str, player_id: str, game_id: str, points: int
    ) -> None:
        self._basarim_kimligi = achievement_id
        self._oyuncu_kimligi = player_id
        self._oyun_kimligi = game_id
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

    @staticmethod
    def validate_points(points: int) -> None:
        tam_sayi_mi = isinstance(points, int) and not isinstance(points, bool)
        if not tam_sayi_mi or points <= 0:
            raise InvalidAchievementPointsError("Başarım puanı pozitif bir tam sayı olmalı.")

    @abstractmethod
    def check_unlock_condition(self, context: dict) -> bool:
        raise NotImplementedError

    @abstractmethod
    def calculate_awarded_points(self) -> int:
        raise NotImplementedError
