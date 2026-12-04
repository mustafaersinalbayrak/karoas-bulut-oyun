from .base import AchievementBase
from .exceptions import (
    AchievementNotFoundError,
    DuplicateAchievementError,
    InvalidAchievementRecordError,
)


class AchievementRepository:
    def __init__(self) -> None:
        self._basarimlar: dict[str, AchievementBase] = {}

    def add(self, achievement: AchievementBase) -> None:
        self._basarimi_dogrula(achievement)
        kimlik = achievement.achievement_id
        if kimlik in self._basarimlar:
            raise DuplicateAchievementError(f"{kimlik} kimlikli başarım zaten kayıtlı.")
        self._basarimlar[kimlik] = achievement

    def get_by_id(self, achievement_id: str) -> AchievementBase:
        kimlik = AchievementBase.validate_id(achievement_id, "Başarım")
        try:
            return self._basarimlar[kimlik]
        except KeyError:
            raise AchievementNotFoundError(f"{kimlik} kimlikli başarım bulunamadı.") from None

    def update(self, achievement: AchievementBase) -> None:
        self._basarimi_dogrula(achievement)
        kimlik = achievement.achievement_id
        self.get_by_id(kimlik)
        self._basarimlar[kimlik] = achievement

    def delete(self, achievement_id: str) -> AchievementBase:
        kimlik = AchievementBase.validate_id(achievement_id, "Başarım")
        try:
            return self._basarimlar.pop(kimlik)
        except KeyError:
            raise AchievementNotFoundError(f"{kimlik} kimlikli başarım bulunamadı.") from None

    def list_all(self) -> list[AchievementBase]:
        return list(self._basarimlar.values())

    def filter_by_player(self, player_id: str) -> list[AchievementBase]:
        kimlik = AchievementBase.validate_id(player_id, "Oyuncu")
        return [basarim for basarim in self._basarimlar.values() if basarim.player_id == kimlik]

    def filter_by_game(self, game_id: str) -> list[AchievementBase]:
        kimlik = AchievementBase.validate_id(game_id, "Oyun")
        return [basarim for basarim in self._basarimlar.values() if basarim.game_id == kimlik]

    @staticmethod
    def _basarimi_dogrula(basarim: AchievementBase) -> None:
        if not isinstance(basarim, AchievementBase):
            raise InvalidAchievementRecordError("Yalnızca başarım nesneleri kaydedilebilir.")
