from abc import ABC, abstractmethod
from enum import Enum
import re
from typing import Any

from app.modules.module_1.exceptions import (
    InvalidGameDataError,
    InvalidGameStateError,
    InvalidTierError,
)


# Oyunların katalog yaşam döngüsü durumlarını tanımlayan numaralandırma
class GameStatus(Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    MAINTENANCE = "maintenance"
    REMOVED = "removed"


# Tüm oyun türleri için soyut temel sınıf
class GameBase(ABC):
    VALID_TIERS: tuple[str, ...] = ("basic", "premium", "family")
    _STATUS_TRANSITIONS: dict[GameStatus, tuple[GameStatus, ...]] = {
        GameStatus.DRAFT: (GameStatus.PUBLISHED, GameStatus.REMOVED),
        GameStatus.PUBLISHED: (GameStatus.MAINTENANCE, GameStatus.REMOVED),
        GameStatus.MAINTENANCE: (GameStatus.PUBLISHED, GameStatus.REMOVED),
        GameStatus.REMOVED: (),
    }

    # Temel oyun özelliklerini doğrulayarak nesneyi başlatır
    def __init__(
        self,
        game_id: str,
        title: str,
        genre: str,
        min_tier: str = "basic",
        play_count: int = 0,
        status: GameStatus = GameStatus.DRAFT,
    ) -> None:
        self.game_id = game_id
        self.title = title
        self.genre = genre
        self.min_tier = min_tier
        self.play_count = play_count
        self._status = self._parse_status(status)

    # Oyun kimliğini döndürür
    @property
    def game_id(self) -> str:
        return self._game_id

    # Oyun kimliğini format kontrolünden geçirerek atar
    @game_id.setter
    def game_id(self, value: str) -> None:
        if not self.validate_game_id(value):
            raise InvalidGameDataError(
                "game_id",
                "Boş olamaz; en az 3 karakterli harf, rakam, '-' veya '_' içermelidir",
            )
        self._game_id = value.strip()

    # Oyun başlığını döndürür
    @property
    def title(self) -> str:
        return self._title

    # Oyun başlığını temizleyip boşluk kontrolü yaparak atar
    @title.setter
    def title(self, value: str) -> None:
        normalized = self.normalize_title(value)
        if len(normalized) < 2:
            raise InvalidGameDataError(
                "title", "Oyun başlığı en az 2 karakter olmalıdır"
            )
        self._title = normalized

    # Oyun türünü döndürür
    @property
    def genre(self) -> str:
        return self._genre

    # Oyun türünü doğrulayarak atar
    @genre.setter
    def genre(self, value: str) -> None:
        if not isinstance(value, str) or len(value.strip()) < 2:
            raise InvalidGameDataError(
                "genre", "Oyun türü en az 2 karakterli metin olmalıdır"
            )
        self._genre = value.strip().lower()

    # Minimum abonelik paket seviyesini döndürür
    @property
    def min_tier(self) -> str:
        return self._min_tier

    # Minimum abonelik paket seviyesini geçerli paketlere göre doğrular
    @min_tier.setter
    def min_tier(self, value: str) -> None:
        if not isinstance(value, str):
            raise InvalidTierError(str(value), self.VALID_TIERS)
        cleaned = value.strip().lower()
        if cleaned not in self.VALID_TIERS:
            raise InvalidTierError(cleaned, self.VALID_TIERS)
        self._min_tier = cleaned

    # Toplam oynanma sayısını döndürür
    @property
    def play_count(self) -> int:
        return self._play_count

    # Oynanma sayısını negatif olmayacak şekilde doğrular
    @play_count.setter
    def play_count(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise InvalidGameDataError(
                "play_count", "Oynanma sayısı 0 veya pozitif tam sayı olmalıdır"
            )
        self._play_count = value

    # Oyunun mevcut yayın durumunu döndürür
    @property
    def status(self) -> GameStatus:
        return self._status

    # Durum geçiş kurallarını denetleyerek yeni durumu atar
    @status.setter
    def status(self, new_status: GameStatus | str) -> None:
        target = self._parse_status(new_status)
        if target == self._status:
            return
        allowed = self._STATUS_TRANSITIONS.get(self._status, ())
        if target not in allowed:
            raise InvalidGameStateError(self._status.value, target.value)
        self._status = target

    # Alt sınıfların donanım ve sunucu kaynak gereksinimini hesaplamasını zorunlu kılar
    @abstractmethod
    def calculate_resource_requirement(self) -> dict[str, Any]:
        pass

    # Alt sınıfların platform uyumluluk özetini üretmesini zorunlu kılar
    @abstractmethod
    def get_compatibility_summary(self) -> str:
        pass

    # Oyunun oynanma sayısını belirtilen miktar kadar artırır
    def increment_play_count(self, step: int = 1) -> int:
        if isinstance(step, bool) or not isinstance(step, int) or step <= 0:
            raise InvalidGameDataError(
                "step", "Artış miktarı pozitif tam sayı olmalıdır"
            )
        self._play_count += step
        return self._play_count

    # Oyunun şu an kullanıcılar tarafından oynanabilir olup olmadığını döndürür
    def is_playable(self) -> bool:
        return self._status == GameStatus.PUBLISHED

    # Oyun nesnesini serileştirilebilir sözlük yapısına dönüştürür
    def to_dict(self) -> dict[str, Any]:
        return {
            "game_type": self.__class__.__name__,
            "game_id": self._game_id,
            "title": self._title,
            "genre": self._genre,
            "min_tier": self._min_tier,
            "play_count": self._play_count,
            "status": self._status.value,
        }

    # Sözlük verisinden temel oyun alanlarını ayrıştırıp alt sınıf örneği üretir
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GameBase":
        if not isinstance(data, dict):
            raise InvalidGameDataError("data", "Sözlük formatında veri bekleniyor")
        required_keys = ("game_id", "title", "genre")
        for key in required_keys:
            if key not in data:
                raise InvalidGameDataError(key, "Zorunlu alan eksik")
        return cls(
            game_id=data["game_id"],
            title=data["title"],
            genre=data["genre"],
            min_tier=data.get("min_tier", "basic"),
            play_count=data.get("play_count", 0),
            status=cls._parse_status(data.get("status", GameStatus.DRAFT)),
        )

    # Sistemde tanımlı tüm geçerli oyun durumlarının listesini döndürür
    @classmethod
    def get_allowed_statuses(cls) -> list[str]:
        return [item.value for item in GameStatus]

    # Oyun kimliğinin geçerli formatta olup olmadığını kontrol eder
    @staticmethod
    def validate_game_id(game_id: Any) -> bool:
        if not isinstance(game_id, str):
            return False
        cleaned = game_id.strip()
        return bool(re.fullmatch(r"[A-Za-z0-9_-]{3,40}", cleaned))

    # Oyun başlığındaki fazla boşlukları temizleyerek standart hale getirir
    @staticmethod
    def normalize_title(title: Any) -> str:
        if not isinstance(title, str):
            raise InvalidGameDataError("title", "Oyun başlığı metin olmalıdır")
        return " ".join(title.strip().split())

    # Metin veya Enum olarak gelen durum değerini GameStatus nesnesine çevirir
    @staticmethod
    def _parse_status(value: GameStatus | str) -> GameStatus:
        if isinstance(value, GameStatus):
            return value
        if isinstance(value, str):
            cleaned = value.strip().lower()
            for item in GameStatus:
                if item.value == cleaned:
                    return item
        raise InvalidGameDataError("status", f"Tanımsız oyun durumu: '{value}'")

    # İki oyun nesnesinin kimlik bazlı eşitliğini kontrol eder
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, GameBase):
            return False
        return self._game_id == other._game_id

    # Oyunun okunabilir teknik temsilini döndürür
    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(id='{self._game_id}', "
            f"title='{self._title}', status='{self._status.value}')"
        )