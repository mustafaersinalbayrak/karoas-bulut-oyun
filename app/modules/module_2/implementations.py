from typing import Any

from app.modules.module_2.base import GameSessionBase, SessionStatus
from app.modules.module_2.exceptions import SessionValidationError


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
