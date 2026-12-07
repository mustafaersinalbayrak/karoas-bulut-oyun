from __future__ import annotations
from typing import Any, TYPE_CHECKING

from app.modules.module_2.base import GameSessionBase, SessionStatus
from app.modules.module_2.exceptions import (
    ConcurrentSessionError,
    GameNotPlayableError,
    InsufficientSubscriptionError,
    InvalidSessionStateError,
    SessionValidationError,
)

if TYPE_CHECKING:
    from app.modules.module_2.repository import SessionRepository


# Standart çözünürlükte çalışan temel bulut oyun oturumu alt sınıfı.
class StandardSession(GameSessionBase):
    _VALID_RESOLUTIONS: dict[str, float] = {
        "720p": 1.0,
        "1080p": 1.25,
    }

    # Standart oturumu çözünürlük ve dakika başı temel maliyet ile başlatır.
    def __init__(
        self,
        session_id: str,
        player_id: str,
        game_id: str,
        duration_minutes: int = 0,
        status: SessionStatus = SessionStatus.QUEUED,
        resolution: str = "1080p",
        base_rate: float = 0.08,
        created_at: str | None = None,
    ) -> None:
        super().__init__(
            session_id=session_id,
            player_id=player_id,
            game_id=game_id,
            duration_minutes=duration_minutes,
            status=status,
            created_at=created_at,
        )
        self._resolution: str = "1080p"
        self._base_rate: float = 0.08
        self.resolution = resolution
        self.base_rate = base_rate

    # Oturum çözünürlüğünü döndürür.
    @property
    def resolution(self) -> str:
        return self._resolution

    # Çözünürlüğün desteklenen standart değerlerden biri olduğunu doğrular.
    @resolution.setter
    def resolution(self, value: str) -> None:
        if not isinstance(value, str) or value.lower() not in self._VALID_RESOLUTIONS:
            allowed = ", ".join(self._VALID_RESOLUTIONS.keys())
            raise SessionValidationError("resolution", f"Desteklenen değerler: {allowed}")
        self._resolution = value.lower()

    # Dakika başı temel sunucu ücretini döndürür.
    @property
    def base_rate(self) -> float:
        return self._base_rate

    # Dakika başı temel ücretin pozitif sayı olmasını doğrular.
    @base_rate.setter
    def base_rate(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise SessionValidationError("base_rate", "0'dan büyük bir sayı olmalıdır.")
        self._base_rate = float(value)

    # Çözünürlük çarpanı ile standart sunucu maliyetini hesaplar.
    def calculate_server_cost(self) -> float:
        multiplier = self._VALID_RESOLUTIONS[self._resolution]
        return round(self.duration_minutes * self._base_rate * multiplier, 2)

    # Standart oturum yayın yapılandırmasını döndürür.
    def get_stream_config(self) -> dict[str, Any]:
        return {
            "profile": "standard",
            "resolution": self._resolution,
            "fps": 60,
            "codec": "H.264",
            "hdr_enabled": False,
        }

    # Çözünürlüğe göre tahmini bant genişliği ihtiyacını Mbps cinsinden döndürür.
    def estimate_bandwidth_mbps(self) -> float:
        return 15.0 if self._resolution == "720p" else 25.0

    # Alt sınıf alanlarını da içeren sözlük temsilini döndürür.
    def to_dict(self) -> dict[str, Any]:
        data = super().to_dict()
        data.update({"resolution": self._resolution, "base_rate": self._base_rate})
        return data

    # Sözlük verisinden StandardSession nesnesi oluşturur.
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StandardSession":
        return cls(
            session_id=data["session_id"],
            player_id=data["player_id"],
            game_id=data["game_id"],
            duration_minutes=data.get("duration_minutes", 0),
            status=SessionStatus(data.get("status", SessionStatus.QUEUED.value)),
            resolution=data.get("resolution", "1080p"),
            base_rate=data.get("base_rate", 0.08),
            created_at=data.get("created_at"),
        )


# Yüksek bit hızı ve HDR destekli 4K bulut oyun oturumu alt sınıfı.
class HighQualitySession(GameSessionBase):
    _BASE_4K_RATE: float = 0.16

    # Yüksek kaliteli oturumu bit hızı ve HDR seçeneğiyle başlatır.
    def __init__(
        self,
        session_id: str,
        player_id: str,
        game_id: str,
        duration_minutes: int = 0,
        status: SessionStatus = SessionStatus.QUEUED,
        bitrate_mbps: int = 45,
        hdr_enabled: bool = True,
        created_at: str | None = None,
    ) -> None:
        super().__init__(
            session_id=session_id,
            player_id=player_id,
            game_id=game_id,
            duration_minutes=duration_minutes,
            status=status,
            created_at=created_at,
        )
        self._bitrate_mbps: int = 45
        self._hdr_enabled: bool = True
        self.bitrate_mbps = bitrate_mbps
        self.hdr_enabled = hdr_enabled

    # Yayın bit hızını Mbps cinsinden döndürür.
    @property
    def bitrate_mbps(self) -> int:
        return self._bitrate_mbps

    # Bit hızının 20 ile 100 Mbps aralığında olmasını doğrular.
    @bitrate_mbps.setter
    def bitrate_mbps(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise SessionValidationError("bitrate_mbps", "Tam sayı olmalıdır.")
        if not (20 <= value <= 100):
            raise SessionValidationError("bitrate_mbps", "20 ile 100 Mbps arasında olmalıdır.")
        self._bitrate_mbps = value

    # HDR desteğinin aktif olup olmadığını döndürür.
    @property
    def hdr_enabled(self) -> bool:
        return self._hdr_enabled

    # HDR bayrağının mantıksal (bool) değer olmasını doğrular.
    @hdr_enabled.setter
    def hdr_enabled(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise SessionValidationError("hdr_enabled", "True veya False olmalıdır.")
        self._hdr_enabled = value

    # Bit hızı ve HDR çarpanını uygulayarak yüksek kaliteli sunucu maliyetini hesaplar.
    def calculate_server_cost(self) -> float:
        bitrate_factor = 1.0 + ((self._bitrate_mbps - 20) / 100.0)
        hdr_multiplier = 1.20 if self._hdr_enabled else 1.0
        cost = self.duration_minutes * self._BASE_4K_RATE * bitrate_factor * hdr_multiplier
        return round(cost, 2)

    # Yüksek kaliteli 4K yayın yapılandırmasını döndürür.
    def get_stream_config(self) -> dict[str, Any]:
        return {
            "profile": "high_quality",
            "resolution": "4K",
            "fps": 60,
            "codec": "HEVC-H.265",
            "bitrate_mbps": self._bitrate_mbps,
            "hdr_enabled": self._hdr_enabled,
        }

    # Bit hızı ve HDR ek yükünü hesaba katarak bant genişliği ihtiyacını döndürür.
    def estimate_bandwidth_mbps(self) -> float:
        overhead = 1.15 if self._hdr_enabled else 1.05
        return round(self._bitrate_mbps * overhead, 2)

    # Alt sınıf alanlarını da içeren sözlük temsilini döndürür.
    def to_dict(self) -> dict[str, Any]:
        data = super().to_dict()
        data.update(
            {
                "bitrate_mbps": self._bitrate_mbps,
                "hdr_enabled": self._hdr_enabled,
            }
        )
        return data

    # Sözlük verisinden HighQualitySession nesnesi oluşturur.
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "HighQualitySession":
        return cls(
            session_id=data["session_id"],
            player_id=data["player_id"],
            game_id=data["game_id"],
            duration_minutes=data.get("duration_minutes", 0),
            status=SessionStatus(data.get("status", SessionStatus.QUEUED.value)),
            bitrate_mbps=data.get("bitrate_mbps", 45),
            hdr_enabled=data.get("hdr_enabled", True),
            created_at=data.get("created_at"),
        )


# Rekabetçi oyunlar için düşük gecikmeli edge sunucu oturumu alt sınıfı.
class LowLatencySession(GameSessionBase):
    _VALID_REGIONS: set[str] = {"eu-central", "eu-west", "tr-istanbul", "us-east"}
    _BASE_EDGE_RATE: float = 0.14

    # Düşük gecikmeli oturumu hedef ping (ms) ve edge bölgesi ile başlatır.
    def __init__(
        self,
        session_id: str,
        player_id: str,
        game_id: str,
        duration_minutes: int = 0,
        status: SessionStatus = SessionStatus.QUEUED,
        target_latency_ms: int = 15,
        edge_region: str = "tr-istanbul",
        created_at: str | None = None,
    ) -> None:
        super().__init__(
            session_id=session_id,
            player_id=player_id,
            game_id=game_id,
            duration_minutes=duration_minutes,
            status=status,
            created_at=created_at,
        )
        self._target_latency_ms: int = 15
        self._edge_region: str = "tr-istanbul"
        self.target_latency_ms = target_latency_ms
        self.edge_region = edge_region

    # Hedef gecikme süresini milisaniye cinsinden döndürür.
    @property
    def target_latency_ms(self) -> int:
        return self._target_latency_ms

    # Hedef gecikmenin 5 ile 50 ms aralığında olmasını doğrular.
    @target_latency_ms.setter
    def target_latency_ms(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise SessionValidationError("target_latency_ms", "Tam sayı olmalıdır.")
        if not (5 <= value <= 50):
            raise SessionValidationError("target_latency_ms", "5 ile 50 ms arasında olmalıdır.")
        self._target_latency_ms = value

    # Edge sunucu bölgesini döndürür.
    @property
    def edge_region(self) -> str:
        return self._edge_region

    # Edge bölgesinin desteklenen sunucu bölgelerinden biri olduğunu doğrular.
    @edge_region.setter
    def edge_region(self, value: str) -> None:
        if not isinstance(value, str) or value.lower() not in self._VALID_REGIONS:
            allowed = ", ".join(sorted(self._VALID_REGIONS))
            raise SessionValidationError("edge_region", f"Desteklenen bölgeler: {allowed}")
        self._edge_region = value.lower()

    # Düşük gecikme hedefine göre artan edge sunucu maliyetini hesaplar.
    def calculate_server_cost(self) -> float:
        latency_premium = 1.35 if self._target_latency_ms <= 15 else 1.10
        return round(self.duration_minutes * self._BASE_EDGE_RATE * latency_premium, 2)

    # Düşük gecikmeli yüksek FPS yayın yapılandırmasını döndürür.
    def get_stream_config(self) -> dict[str, Any]:
        return {
            "profile": "low_latency",
            "resolution": "1080p",
            "fps": 120,
            "codec": "AV1-LowLatency",
            "target_latency_ms": self._target_latency_ms,
            "edge_region": self._edge_region,
        }

    # Yüksek kare hızı için gereken bant genişliğini Mbps cinsinden döndürür.
    def estimate_bandwidth_mbps(self) -> float:
        return 35.0 if self._target_latency_ms <= 15 else 28.0

    # Alt sınıf alanlarını da içeren sözlük temsilini döndürür.
    def to_dict(self) -> dict[str, Any]:
        data = super().to_dict()
        data.update(
            {
                "target_latency_ms": self._target_latency_ms,
                "edge_region": self._edge_region,
            }
        )
        return data

    # Sözlük verisinden LowLatencySession nesnesi oluşturur.
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LowLatencySession":
        return cls(
            session_id=data["session_id"],
            player_id=data["player_id"],
            game_id=data["game_id"],
            duration_minutes=data.get("duration_minutes", 0),
            status=SessionStatus(data.get("status", SessionStatus.QUEUED.value)),
            target_latency_ms=data.get("target_latency_ms", 15),
            edge_region=data.get("edge_region", "tr-istanbul"),
            created_at=data.get("created_at"),
        )


# Oturum yaşam döngüsü, maliyet analizi ve modüller arası entegrasyonu yöneten servis sınıfı.
class SessionService:
    # Depo nesnesi ve oyuncu başı eş zamanlı oturum limiti ile servisi başlatır.
    def __init__(
        self,
        repository: SessionRepository | None = None,
        max_concurrent_per_player: int = 1,
    ) -> None:
        if repository is None:
            from app.modules.module_2.repository import SessionRepository as DefaultRepo
            repository = DefaultRepo()
        if isinstance(max_concurrent_per_player, bool) or max_concurrent_per_player < 1:
            raise SessionValidationError("max_concurrent_per_player", "En az 1 olmalıdır.")
        self._repository = repository
        self._max_concurrent_per_player = max_concurrent_per_player

    # Bağlı repository nesnesini döndürür.
    @property
    def repository(self) -> SessionRepository:
        return self._repository

    # Oyuncu başına izin verilen eş zamanlı aktif oturum limitini döndürür.
    @property
    def max_concurrent_per_player(self) -> int:
        return self._max_concurrent_per_player

    # Yeni bir oturumu katalog, abonelik ve eş zamanlılık kurallarıyla başlatır.
    def start_session(
        self,
        session: GameSessionBase,
        catalog_service: Any | None = None,
        subscription_service: Any | None = None,
    ) -> GameSessionBase:
        if not isinstance(session, GameSessionBase):
            raise SessionValidationError("session", "GameSessionBase alt sınıfı olmalıdır.")

        if catalog_service is not None:
            if not catalog_service.is_game_playable(session.game_id):
                raise GameNotPlayableError(session.game_id)

        if subscription_service is not None:
            if not subscription_service.has_active_subscription(session.player_id, min_minutes=1):
                raise InsufficientSubscriptionError(session.player_id)

        active_for_player = self._repository.get_active_sessions_by_player(session.player_id)
        if len(active_for_player) >= self._max_concurrent_per_player:
            raise ConcurrentSessionError(session.player_id, len(active_for_player))

        session.status = SessionStatus.RUNNING
        try:
            self._repository.get_by_id(session.session_id)
            self._repository.update(session)
        except Exception:
            self._repository.add(session)

        if catalog_service is not None and hasattr(catalog_service, "increment_play_count"):
            catalog_service.increment_play_count(session.game_id)

        return session

    # Çalışmakta olan bir oturumu duraklatır.
    def pause_session(self, session_id: str) -> GameSessionBase:
        session = self._repository.get_by_id(session_id)
        session.status = SessionStatus.PAUSED
        return self._repository.update(session)

    # Duraklatılmış bir oturumu kaldığı yerden devam ettirir.
    def resume_session(self, session_id: str) -> GameSessionBase:
        session = self._repository.get_by_id(session_id)
        session.status = SessionStatus.RUNNING
        return self._repository.update(session)

    # Oturumu sonlandırır, süreyi abonelikten düşer ve başarım ilerlemesini tetikler.
    def finish_session(
        self,
        session_id: str,
        played_minutes: int,
        subscription_service: Any | None = None,
        achievement_service: Any | None = None,
    ) -> dict[str, Any]:
        validated_minutes = GameSessionBase.validate_duration(played_minutes)
        session = self._repository.get_by_id(session_id)
        if session.status == SessionStatus.FINISHED:
            raise InvalidSessionStateError(session.status.value, SessionStatus.FINISHED.value)

        if validated_minutes > 0:
            session.add_duration(validated_minutes)
        session.status = SessionStatus.FINISHED
        self._repository.update(session)

        remaining_minutes: int | None = None
        if subscription_service is not None and validated_minutes > 0:
            remaining_minutes = subscription_service.deduct_remaining_minutes(
                session.player_id, validated_minutes
            )

        unlocked_achievements: list[Any] = []
        if achievement_service is not None:
            unlocked_achievements = achievement_service.update_progress_from_session(
                session.player_id, session.game_id, session.duration_minutes
            )

        return {
            "session_id": session.session_id,
            "player_id": session.player_id,
            "game_id": session.game_id,
            "status": session.status.value,
            "duration_minutes": session.duration_minutes,
            "formatted_duration": GameSessionBase.format_duration(session.duration_minutes),
            "server_cost": session.calculate_server_cost(),
            "remaining_minutes": remaining_minutes,
            "unlocked_achievements": unlocked_achievements,
        }

    # Henüz başlamamış (queued) bir oturumu iptal ederek sonlandırır.
    def cancel_queued_session(self, session_id: str) -> GameSessionBase:
        session = self._repository.get_by_id(session_id)
        if session.status != SessionStatus.QUEUED:
            raise InvalidSessionStateError(session.status.value, "cancel_queued")
        session.status = SessionStatus.FINISHED
        return self._repository.update(session)

    # Aktif bir oturumun oynanan süresine ek dakika ilave eder.
    def extend_session_duration(self, session_id: str, extra_minutes: int) -> int:
        session = self._repository.get_by_id(session_id)
        if not session.is_active():
            raise InvalidSessionStateError(session.status.value, "extend_duration")
        total = session.add_duration(extra_minutes)
        self._repository.update(session)
        return total

    # Tek bir oturumun kalite profiline göre sunucu maliyetini hesaplar.
    def calculate_session_cost(self, session_id: str) -> float:
        session = self._repository.get_by_id(session_id)
        return session.calculate_server_cost()

    # ÇOK BİÇİMLİLİK #1: Farklı oturum alt sınıflarının toplam sunucu maliyetini hesaplar.
    def calculate_total_server_cost(
        self, sessions: list[GameSessionBase] | None = None
    ) -> float:
        target_sessions = sessions if sessions is not None else self._repository.list_all()
        total = sum(item.calculate_server_cost() for item in target_sessions)
        return round(total, 2)

    # ÇOK BİÇİMLİLİK #2: Verilen herhangi bir oturumun bant genişliği ve yayın özetini döndürür.
    def estimate_bandwidth(self, session: GameSessionBase) -> dict[str, Any]:
        if not isinstance(session, GameSessionBase):
            raise SessionValidationError("session", "GameSessionBase alt sınıfı olmalıdır.")
        config = session.get_stream_config()
        return {
            "session_id": session.session_id,
            "session_type": session.__class__.__name__,
            "profile": config["profile"],
            "estimated_mbps": session.estimate_bandwidth_mbps(),
            "stream_config": config,
        }

    # ÇOK BİÇİMLİLİK #3: Depodaki tüm oturumları kalite profiline göre gruplayıp raporlar.
    def generate_quality_report(self) -> dict[str, dict[str, Any]]:
        report: dict[str, dict[str, Any]] = {}
        for session in self._repository.list_all():
            profile = session.get_stream_config()["profile"]
            if profile not in report:
                report[profile] = {
                    "session_count": 0,
                    "total_minutes": 0,
                    "total_cost": 0.0,
                    "avg_bandwidth_mbps": 0.0,
                    "_bandwidth_sum": 0.0,
                }
            entry = report[profile]
            entry["session_count"] += 1
            entry["total_minutes"] += session.duration_minutes
            entry["total_cost"] = round(entry["total_cost"] + session.calculate_server_cost(), 2)
            entry["_bandwidth_sum"] += session.estimate_bandwidth_mbps()

        for entry in report.values():
            count = entry["session_count"]
            entry["avg_bandwidth_mbps"] = round(entry["_bandwidth_sum"] / count, 2)
            del entry["_bandwidth_sum"]
        return report

    # Belirli bir oyuncunun tüm oturum geçmişini listeler.
    def get_player_session_history(self, player_id: str) -> list[dict[str, Any]]:
        sessions = self._repository.filter_by_player(player_id)
        return [
            {
                "session_id": s.session_id,
                "game_id": s.game_id,
                "session_type": s.__class__.__name__,
                "status": s.status.value,
                "duration_minutes": s.duration_minutes,
                "server_cost": s.calculate_server_cost(),
            }
            for s in sessions
        ]

    # Belirli bir oyuncunun toplam oyun süresini dakika ve metin olarak döndürür.
    def get_player_total_playtime(self, player_id: str) -> dict[str, Any]:
        sessions = self._repository.filter_by_player(player_id)
        total_minutes = sum(s.duration_minutes for s in sessions)
        return {
            "player_id": player_id,
            "session_count": len(sessions),
            "total_minutes": total_minutes,
            "formatted": GameSessionBase.format_duration(total_minutes),
        }

    # Platform genelindeki eş zamanlı aktif oturum sayısını döndürür.
    def get_concurrent_session_count(self) -> int:
        return self._repository.count_active_sessions()

    # Şu anda aktif olan (running veya paused) tüm oturumları döndürür.
    def get_active_sessions(self) -> list[GameSessionBase]:
        return [s for s in self._repository.list_all() if s.is_active()]

    # Sunucu maliyeti en yüksek oturumları büyükten küçüğe sıralayarak döndürür.
    def get_most_expensive_sessions(self, limit: int = 5) -> list[GameSessionBase]:
        if isinstance(limit, bool) or limit < 1:
            raise SessionValidationError("limit", "En az 1 olmalıdır.")
        all_sessions = self._repository.list_all()
        ordered = sorted(all_sessions, key=lambda s: s.calculate_server_cost(), reverse=True)
        return ordered[:limit]

    # Yalnızca tamamlanmış (finished) bir oturumu depodan kalıcı olarak siler.
    def remove_finished_session(self, session_id: str) -> GameSessionBase:
        session = self._repository.get_by_id(session_id)
        if session.status != SessionStatus.FINISHED:
            raise InvalidSessionStateError(session.status.value, "delete_active_session")
        return self._repository.delete(session_id)

    # Depodaki oturumları JSON dosyasına dışa aktarır.
    def export_sessions(self, file_path: str) -> int:
        return self._repository.save_to_json(file_path)

    # JSON dosyasındaki oturumları depoya içe aktarır.
    def import_sessions(self, file_path: str) -> int:
        return self._repository.load_from_json(file_path)
