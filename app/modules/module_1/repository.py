import json
from pathlib import Path
from typing import Any

from app.modules.module_1.base import GameBase, GameStatus
from app.modules.module_1.exceptions import (
    CatalogStorageError,
    DuplicateGameError,
    GameNotFoundError,
    InvalidGameDataError,
    InvalidTierError,
)


# Oyun nesnelerini bellekte ve JSON dosyasında yöneten depo sınıfı
class CatalogRepository:
    # Boş oyun deposu sözlüğünü başlatır
    def __init__(self) -> None:
        self._games: dict[str, GameBase] = {}

    # Depoya yeni bir oyun nesnesi ekler ve eklenen oyunu döndürür
    def add(self, game: GameBase) -> GameBase:
        if not isinstance(game, GameBase):
            raise InvalidGameDataError("game", "GameBase türevi bir nesne bekleniyor")
        if game.game_id in self._games:
            raise DuplicateGameError(game.game_id)
        self._games[game.game_id] = game
        return game

    # Depoda var olan bir oyunun kaydını günceller
    def update(self, game: GameBase) -> GameBase:
        if not isinstance(game, GameBase):
            raise InvalidGameDataError("game", "GameBase türevi bir nesne bekleniyor")
        if game.game_id not in self._games:
            raise GameNotFoundError(game.game_id)
        self._games[game.game_id] = game
        return game

    # Verilen kimliğe sahip oyunu depodan siler ve silinen nesneyi döndürür
    def delete(self, game_id: str) -> GameBase:
        if game_id not in self._games:
            raise GameNotFoundError(game_id)
        return self._games.pop(game_id)

    # Kimliğe göre oyunu bulur ve bulamazsa GameNotFoundError fırlatır
    def get_by_id(self, game_id: str) -> GameBase:
        if game_id not in self._games:
            raise GameNotFoundError(game_id)
        return self._games[game_id]

    # Kimliğe göre oyunu arar ve bulunamazsa None döndürür
    def find_by_id(self, game_id: str) -> GameBase | None:
        return self._games.get(game_id)

    # Belirtilen oyun kimliğinin depoda kayıtlı olup olmadığını kontrol eder
    def exists(self, game_id: str) -> bool:
        return game_id in self._games

    # Depodaki tüm oyunların listesini döndürür
    def list_all(self) -> list[GameBase]:
        return list(self._games.values())

    # Oyun türüne göre büyük-küçük harf duyarsız filtreleme yapar
    def filter_by_genre(self, genre: str) -> list[GameBase]:
        if not isinstance(genre, str) or not genre.strip():
            raise InvalidGameDataError("genre", "Filtrelenecek tür boş olamaz")
        cleaned = genre.strip().lower()
        return [game for game in self._games.values() if game.genre == cleaned]

    # Yayın durumuna göre oyunları filtreler
    def filter_by_status(self, status: GameStatus | str) -> list[GameBase]:
        target_status = GameBase._parse_status(status)
        return [game for game in self._games.values() if game.status == target_status]

    # Minimum abonelik paket seviyesine göre oyunları filtreler
    def filter_by_tier(self, min_tier: str) -> list[GameBase]:
        if not isinstance(min_tier, str):
            raise InvalidTierError(str(min_tier), GameBase.VALID_TIERS)
        cleaned = min_tier.strip().lower()
        if cleaned not in GameBase.VALID_TIERS:
            raise InvalidTierError(cleaned, GameBase.VALID_TIERS)
        return [game for game in self._games.values() if game.min_tier == cleaned]

    # Depodaki toplam oyun sayısını döndürür
    def count(self) -> int:
        return len(self._games)

    # Her yayın durumundaki oyun sayısını sözlük olarak raporlar
    def count_by_status(self) -> dict[str, int]:
        counts = {status.value: 0 for status in GameStatus}
        for game in self._games.values():
            counts[game.status.value] += 1
        return counts

    # Depodaki tüm kayıtları temizler
    def clear(self) -> None:
        self._games.clear()

    # Depodaki tüm oyunları belirtilen JSON dosyasına kaydeder
    def save_to_json(self, file_path: str | Path) -> Path:
        target_path = Path(file_path)
        payload = [game.to_dict() for game in self._games.values()]
        try:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as exc:
            raise CatalogStorageError("save_to_json", str(exc)) from exc
        return target_path

    # Belirtilen JSON dosyasındaki oyun kayıtlarını okuyup depoya yükler
    def load_from_json(self, file_path: str | Path, clear_existing: bool = True) -> int:
        source_path = Path(file_path)
        if not source_path.exists():
            raise CatalogStorageError("load_from_json", f"Dosya bulunamadı: '{source_path}'")
        try:
            raw_text = source_path.read_text(encoding="utf-8")
            records = json.loads(raw_text)
        except (OSError, json.JSONDecodeError) as exc:
            raise CatalogStorageError("load_from_json", str(exc)) from exc
        if not isinstance(records, list):
            raise CatalogStorageError("load_from_json", "JSON kök yapısı liste olmalıdır")
        if clear_existing:
            self._games.clear()
        loaded_count = 0
        for item in records:
            game = self._deserialize_game(item)
            self.add(game)
            loaded_count += 1
        return loaded_count

    # Sözlük verisindeki oyun tipine göre uygun alt sınıf nesnesini üretir
    @staticmethod
    def _deserialize_game(item: dict[str, Any]) -> GameBase:
        from app.modules.module_1.implementations import (
            MultiplayerGame,
            SinglePlayerGame,
            VirtualRealityGame,
        )

        if not isinstance(item, dict):
            raise InvalidGameDataError("item", "JSON kaydı sözlük formatında olmalıdır")
        type_map: dict[str, type[GameBase]] = {
            "SinglePlayerGame": SinglePlayerGame,
            "MultiplayerGame": MultiplayerGame,
            "VirtualRealityGame": VirtualRealityGame,
        }
        game_type = item.get("game_type")
        if game_type not in type_map:
            raise InvalidGameDataError("game_type", f"Bilinmeyen oyun sınıfı: '{game_type}'")
        return type_map[game_type].from_dict(item)