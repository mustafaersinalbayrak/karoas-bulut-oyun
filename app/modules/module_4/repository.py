from .base import AchievementBase
from .exceptions import (
    AchievementNotFoundError,
    DuplicateAchievementError,
    DuplicateFriendshipError,
    FriendshipNotFoundError,
    InvalidAchievementRecordError,
    SelfFriendshipError,
)


class AchievementRepository:
    def __init__(self) -> None:
        self._basarimlar: dict[str, AchievementBase] = {}
        self._arkadaslar: dict[str, set[str]] = {}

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

    def add_friend(self, player_id: str, friend_id: str) -> None:
        self._arkadaslik_kimliklerini_dogrula(player_id, friend_id)
        if friend_id in self._arkadaslar.get(player_id, ()):
            raise DuplicateFriendshipError("Bu iki oyuncu zaten arkadaş.")

        self._arkadaslar.setdefault(player_id, set()).add(friend_id)
        self._arkadaslar.setdefault(friend_id, set()).add(player_id)

    def remove_friend(self, player_id: str, friend_id: str) -> None:
        self._arkadaslik_kimliklerini_dogrula(player_id, friend_id)
        if friend_id not in self._arkadaslar.get(player_id, ()):
            raise FriendshipNotFoundError("Bu iki oyuncu arasında arkadaşlık bulunamadı.")

        for oyuncu, arkadas in ((player_id, friend_id), (friend_id, player_id)):
            arkadas_listesi = self._arkadaslar[oyuncu]
            arkadas_listesi.remove(arkadas)
            if not arkadas_listesi:
                del self._arkadaslar[oyuncu]

    def list_friends(self, player_id: str) -> list[str]:
        kimlik = AchievementBase.validate_id(player_id, "Oyuncu")
        return sorted(self._arkadaslar.get(kimlik, ()))

    @staticmethod
    def _arkadaslik_kimliklerini_dogrula(oyuncu: str, arkadas: str) -> None:
        AchievementBase.validate_id(oyuncu, "Oyuncu")
        AchievementBase.validate_id(arkadas, "Arkadaş")
        if oyuncu == arkadas:
            raise SelfFriendshipError("Bir oyuncu kendisini arkadaş olarak ekleyemez.")

    @staticmethod
    def _basarimi_dogrula(basarim: AchievementBase) -> None:
        if not isinstance(basarim, AchievementBase):
            raise InvalidAchievementRecordError("Yalnızca başarım nesneleri kaydedilebilir.")
