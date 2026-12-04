from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

from app.modules.module_2.exceptions import (
    InvalidSessionStateError,
    SessionValidationError,
)


# Bir oyun oturumunun yaşam döngüsü durumlarını tanımlayan Enum sınıfı.
class SessionStatus(Enum):
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    FINISHED = "finished"


# Tüm bulut oyun oturumları için soyut taban sınıf (ABC).
class GameSessionBase(ABC):
    # Durumlar arası izin verilen geçiş matrisini tutar.
    _ALLOWED_TRANSITIONS: dict[SessionStatus, set[SessionStatus]] = {
        SessionStatus.QUEUED: {SessionStatus.RUNNING, SessionStatus.FINISHED},
        SessionStatus.RUNNING: {SessionStatus.PAUSED, SessionStatus.FINISHED},
        SessionStatus.PAUSED: {SessionStatus.RUNNING, SessionStatus.FINISHED},
        SessionStatus.FINISHED: set(),
    }

    # Temel oturum özelliklerini doğrulayarak nesneyi başlatır.
    def __init__(
        self,
        session_id: str,
        player_id: str,
        game_id: str,
        duration_minutes: int = 0,
        status: SessionStatus = SessionStatus.QUEUED,
        created_at: str | None = None,
    ) -> None:
        self._session_id: str = ""
        self._player_id: str = ""
        self._game_id: str = ""
        self._duration_minutes: int = 0
        self._status: SessionStatus = SessionStatus.QUEUED
        self._created_at: str = created_at or self.current_utc_timestamp()
        self._started_at: str | None = None
        self._ended_at: str | None = None
        self._pause_count: int = 0

        self.session_id = session_id
        self.player_id = player_id
        self.game_id = game_id
        self.duration_minutes = duration_minutes
        self._set_initial_status(status)

    # Başlangıç durumunun geçerli bir SessionStatus Enum değeri olmasını sağlar.
    def _set_initial_status(self, status: SessionStatus | str) -> None:
        if isinstance(status, str):
            try:
                status = SessionStatus(status.lower())
            except ValueError as exc:
                raise SessionValidationError("status", f"Bilinmeyen durum: {status}") from exc
        if not isinstance(status, SessionStatus):
            raise SessionValidationError("status", "Durum SessionStatus türünde olmalıdır.")
        self._status = status

    # Oturum kimliğini döndürür.
    @property
    def session_id(self) -> str:
        return self._session_id

    # Oturum kimliğini doğrular ve iç alana atar.
    @session_id.setter
    def session_id(self, value: str) -> None:
        self._session_id = self.validate_identifier(value, "session_id")

    # Oyuncu kimliğini döndürür.
    @property
    def player_id(self) -> str:
        return self._player_id

    # Oyuncu kimliğini doğrular ve iç alana atar.
    @player_id.setter
    def player_id(self, value: str) -> None:
        self._player_id = self.validate_identifier(value, "player_id")

    # Oyun kimliğini döndürür.
    @property
    def game_id(self) -> str:
        return self._game_id

    # Oyun kimliğini doğrular ve iç alana atar.
    @game_id.setter
    def game_id(self, value: str) -> None:
        self._game_id = self.validate_identifier(value, "game_id")

    # Oturum süresini dakika cinsinden döndürür.
    @property
    def duration_minutes(self) -> int:
        return self._duration_minutes

    # Oturum süresinin negatif olmamasını doğrulayarak iç alana atar.
    @duration_minutes.setter
    def duration_minutes(self, value: int) -> None:
        self._duration_minutes = self.validate_duration(value)

    # Oturumun mevcut durumunu döndürür.
    @property
    def status(self) -> SessionStatus:
        return self._status

    # Durum geçiş matrisini kontrol ederek oturum durumunu günceller.
    @status.setter
    def status(self, new_status: SessionStatus) -> None:
        if not isinstance(new_status, SessionStatus):
            raise SessionValidationError("status", "Durum SessionStatus türünde olmalıdır.")
        if new_status == self._status:
            return
        allowed = self._ALLOWED_TRANSITIONS.get(self._status, set())
        if new_status not in allowed:
            raise InvalidSessionStateError(self._status.value, new_status.value)
        self._status = new_status
        if new_status == SessionStatus.RUNNING and self._started_at is None:
            self._started_at = self.current_utc_timestamp()
        elif new_status == SessionStatus.PAUSED:
            self._pause_count += 1
        elif new_status == SessionStatus.FINISHED:
            self._ended_at = self.current_utc_timestamp()

    # Oturumun oluşturulma zaman damgasını döndürür.
    @property
    def created_at(self) -> str:
        return self._created_at

    # Oturumun başlangıç zaman damgasını döndürür.
    @property
    def started_at(self) -> str | None:
        return self._started_at

    # Oturumun bitiş zaman damgasını döndürür.
    @property
    def ended_at(self) -> str | None:
        return self._ended_at

    # Oturumun kaç kez duraklatıldığını döndürür.
    @property
    def pause_count(self) -> int:
        return self._pause_count

    # Oturumun şu anda aktif (running veya paused) olup olmadığını döndürür.
    def is_active(self) -> bool:
        return self._status in {SessionStatus.RUNNING, SessionStatus.PAUSED}

    # Oturuma ek oyun süresi ekler ve toplam süreyi döndürür.
    def add_duration(self, extra_minutes: int) -> int:
        validated = self.validate_duration(extra_minutes)
        if validated == 0:
            raise SessionValidationError("extra_minutes", "Eklenecek süre 0'dan büyük olmalıdır.")
        if self._status == SessionStatus.FINISHED:
            raise InvalidSessionStateError(self._status.value, "add_duration")
        self._duration_minutes += validated
        return self._duration_minutes

    # Oturumun ortak alanlarını JSON uyumlu sözlüğe dönüştürür.
    def to_dict(self) -> dict[str, Any]:
        return {
            "session_type": self.__class__.__name__,
            "session_id": self._session_id,
            "player_id": self._player_id,
            "game_id": self._game_id,
            "duration_minutes": self._duration_minutes,
            "status": self._status.value,
            "created_at": self._created_at,
            "started_at": self._started_at,
            "ended_at": self._ended_at,
            "pause_count": self._pause_count,
        }

    # Kalite ve süreye göre sunucu maliyetini hesaplayan soyut metot.
    @abstractmethod
    def calculate_server_cost(self) -> float:
        pass

    # Oturumun yayın yapılandırma detaylarını döndüren soyut metot.
    @abstractmethod
    def get_stream_config(self) -> dict[str, Any]:
        pass

    # Oturumun tahmini ağ bant genişliği ihtiyacını Mbps cinsinden döndüren soyut metot.
    @abstractmethod
    def estimate_bandwidth_mbps(self) -> float:
        pass

    # Verilen durumdan hangi durumlara geçilebileceğini döndüren sınıf metodu.
    @classmethod
    def get_allowed_transitions(cls, status: SessionStatus) -> list[str]:
        return sorted(item.value for item in cls._ALLOWED_TRANSITIONS.get(status, set()))

    # Otomatik UUID ile kuyrukta (queued) yeni bir oturum üreten sınıf metodu.
    @classmethod
    def create_queued_session(
        cls,
        player_id: str,
        game_id: str,
        **kwargs: Any,
    ) -> "GameSessionBase":
        generated_id = f"SES-{uuid.uuid4().hex[:8].upper()}"
        return cls(
            session_id=generated_id,
            player_id=player_id,
            game_id=game_id,
            duration_minutes=0,
            status=SessionStatus.QUEUED,
            **kwargs,
        )

    # Sözlük verisinden ilgili alt sınıf nesnesini yeniden oluşturan sınıf metodu.
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GameSessionBase":
        if not isinstance(data, dict):
            raise SessionValidationError("data", "Sözlük formatında veri bekleniyor.")
        return cls(
            session_id=data["session_id"],
            player_id=data["player_id"],
            game_id=data["game_id"],
            duration_minutes=data.get("duration_minutes", 0),
            status=SessionStatus(data.get("status", SessionStatus.QUEUED.value)),
            created_at=data.get("created_at"),
        )

    # Kimlik alanlarının boş olmayan metin olduğunu doğrulayan statik metot.
    @staticmethod
    def validate_identifier(value: str, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise SessionValidationError(field_name, "Boş olmayan bir metin olmalıdır.")
        return value.strip()

    # Dakika değerinin negatif olmayan tam sayı olduğunu doğrulayan statik metot.
    @staticmethod
    def validate_duration(minutes: int) -> int:
        if isinstance(minutes, bool) or not isinstance(minutes, int):
            raise SessionValidationError("duration_minutes", "Tam sayı olmalıdır.")
        if minutes < 0:
            raise SessionValidationError("duration_minutes", "Negatif olamaz.")
        return minutes

    # Dakika cinsinden süreyi 'X sa Y dk' biçiminde okunabilir metne çeviren statik metot.
    @staticmethod
    def format_duration(minutes: int) -> str:
        validated = GameSessionBase.validate_duration(minutes)
        hours, rem = divmod(validated, 60)
        if hours == 0:
            return f"{rem} dk"
        return f"{hours} sa {rem} dk"

    # UTC zaman damgasını ISO-8601 formatında üreten statik metot.
    @staticmethod
    def current_utc_timestamp() -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # İki oturum nesnesinin kimlik bazlı eşitliğini kontrol eder.
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, GameSessionBase):
            return False
        return self._session_id == other._session_id

    # Oturumun okunabilir teknik temsilini döndürür.
    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(session_id='{self._session_id}', "
            f"player_id='{self._player_id}', game_id='{self._game_id}', "
            f"duration={self._duration_minutes}m, status='{self._status.value}')"
        )
