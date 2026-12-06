import json
from pathlib import Path
from typing import Any

from app.modules.module_2.base import GameSessionBase, SessionStatus
from app.modules.module_2.exceptions import (
    DuplicateSessionError,
    SessionNotFoundError,
    SessionStorageError,
    SessionValidationError,
)
from app.modules.module_2.implementations import (
    HighQualitySession,
    LowLatencySession,
    StandardSession,
)


# Oturum kayıtlarını bellekte ve isteğe bağlı JSON dosyasında yöneten depo sınıfı.
class SessionRepository:
    _SESSION_TYPE_MAP: dict[str, type[GameSessionBase]] = {
        "StandardSession": StandardSession,
        "HighQualitySession": HighQualitySession,
        "LowLatencySession": LowLatencySession,
    }

    # Boş bellek içi oturum deposunu başlatır.
    def __init__(self) -> None:
        self._sessions: dict[str, GameSessionBase] = {}

    # Depoya yeni bir oturum ekler; aynı ID varsa hata fırlatır.
    def add(self, session: GameSessionBase) -> GameSessionBase:
        if not isinstance(session, GameSessionBase):
            raise SessionValidationError("session", "GameSessionBase alt sınıfı bekleniyor.")
        if session.session_id in self._sessions:
            raise DuplicateSessionError(session.session_id)
        self._sessions[session.session_id] = session
        return session

    # Mevcut bir oturumu günceller; kayıt yoksa hata fırlatır.
    def update(self, session: GameSessionBase) -> GameSessionBase:
        if not isinstance(session, GameSessionBase):
            raise SessionValidationError("session", "GameSessionBase alt sınıfı bekleniyor.")
        if session.session_id not in self._sessions:
            raise SessionNotFoundError(session.session_id)
        self._sessions[session.session_id] = session
        return session

    # Belirtilen kimlikteki oturumu depodan siler ve silinen nesneyi döndürür.
    def delete(self, session_id: str) -> GameSessionBase:
        if session_id not in self._sessions:
            raise SessionNotFoundError(session_id)
        return self._sessions.pop(session_id)

    # Kimliğine göre oturumu bulur; yoksa hata fırlatır.
    def get_by_id(self, session_id: str) -> GameSessionBase:
        session = self._sessions.get(session_id)
        if session is None:
            raise SessionNotFoundError(session_id)
        return session

    # Depodaki tüm oturumların listesini döndürür.
    def list_all(self) -> list[GameSessionBase]:
        return list(self._sessions.values())

    # Belirli bir oyuncuya ait tüm oturumları filtreler.
    def filter_by_player(self, player_id: str) -> list[GameSessionBase]:
        cleaned = GameSessionBase.validate_identifier(player_id, "player_id")
        return [s for s in self._sessions.values() if s.player_id == cleaned]

    # Belirli bir oyuna ait tüm oturumları filtreler.
    def filter_by_game(self, game_id: str) -> list[GameSessionBase]:
        cleaned = GameSessionBase.validate_identifier(game_id, "game_id")
        return [s for s in self._sessions.values() if s.game_id == cleaned]

    # Belirli bir durumdaki (queued, running, paused, finished) oturumları filtreler.
    def filter_by_status(self, status: SessionStatus) -> list[GameSessionBase]:
        if not isinstance(status, SessionStatus):
            raise SessionValidationError("status", "SessionStatus türünde olmalıdır.")
        return [s for s in self._sessions.values() if s.status == status]

    # Belirli bir oturum alt sınıfına göre kayıtları filtreler.
    def filter_by_type(self, session_cls: type[GameSessionBase]) -> list[GameSessionBase]:
        return [s for s in self._sessions.values() if isinstance(s, session_cls)]

    # Şu anda aktif (running veya paused) olan oturumların sayısını döndürür.
    def count_active_sessions(self) -> int:
        return sum(1 for s in self._sessions.values() if s.is_active())

    # Belirli bir oyuncunun aktif oturumlarını listeler.
    def get_active_sessions_by_player(self, player_id: str) -> list[GameSessionBase]:
        cleaned = GameSessionBase.validate_identifier(player_id, "player_id")
        return [
            s
            for s in self._sessions.values()
            if s.player_id == cleaned and s.is_active()
        ]

    # Depodaki toplam oturum sayısını döndürür.
    def count_all(self) -> int:
        return len(self._sessions)

    # Depodaki tüm kayıtları temizler.
    def clear(self) -> None:
        self._sessions.clear()

    # Tüm oturum kayıtlarını JSON dosyasına kaydeder.
    def save_to_json(self, file_path: str | Path) -> int:
        path = Path(file_path)
        payload: list[dict[str, Any]] = [s.to_dict() for s in self._sessions.values()]
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            return len(payload)
        except OSError as exc:
            raise SessionStorageError(str(path), str(exc)) from exc

    # JSON dosyasındaki oturum kayıtlarını uygun alt sınıflarla depoya yükler.
    def load_from_json(self, file_path: str | Path) -> int:
        path = Path(file_path)
        if not path.exists():
            raise SessionStorageError(str(path), "Dosya bulunamadı.")
        try:
            raw_data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise SessionStorageError(str(path), str(exc)) from exc

        loaded_count = 0
        for item in raw_data:
            session_type = item.get("session_type", "")
            cls = self._SESSION_TYPE_MAP.get(session_type)
            if cls is None:
                raise SessionStorageError(str(path), f"Desteklenmeyen oturum türü: {session_type}")
            session = cls.from_dict(item)
            self._sessions[session.session_id] = session
            loaded_count += 1
        return loaded_count
