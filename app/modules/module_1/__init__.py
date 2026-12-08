"""Bulut Oyun Platformu - Modül 1 (Oyun Kataloğu ve Lisans/Erişim Yönetimi)."""

from app.modules.module_1.base import GameBase, GameStatus
from app.modules.module_1.demo import run_demo
from app.modules.module_1.exceptions import (
    CatalogError,
    CatalogStorageError,
    DuplicateGameError,
    GameNotFoundError,
    GameNotPlayableError,
    InvalidGameDataError,
    InvalidGameStateError,
    InvalidTierError,
)
from app.modules.module_1.implementations import (
    CatalogService,
    MultiplayerGame,
    SinglePlayerGame,
    VirtualRealityGame,
)
from app.modules.module_1.repository import CatalogRepository

__version__ = "1.0.0"

# Modül dışından doğrudan içe aktarılabilecek tüm herkese açık bileşenler
__all__ = [
    "__version__",
    "GameBase",
    "GameStatus",
    "SinglePlayerGame",
    "MultiplayerGame",
    "VirtualRealityGame",
    "CatalogRepository",
    "CatalogService",
    "CatalogError",
    "InvalidGameDataError",
    "InvalidTierError",
    "InvalidGameStateError",
    "DuplicateGameError",
    "GameNotFoundError",
    "GameNotPlayableError",
    "CatalogStorageError",
    "run_demo",
]