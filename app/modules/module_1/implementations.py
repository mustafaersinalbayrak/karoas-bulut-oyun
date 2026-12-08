from typing import Any

from app.modules.module_1.base import GameBase, GameStatus
from app.modules.module_1.exceptions import (
    GameNotPlayableError,
    InvalidGameDataError,
    InvalidTierError,
)
from app.modules.module_1.repository import CatalogRepository


# Tek oyunculu hikaye ve bölüm tabanlı oyunları temsil eden alt sınıf
class SinglePlayerGame(GameBase):
    # Tek oyunculu oyun özelliklerini doğrulayarak nesneyi başlatır
    def __init__(
        self,
        game_id: str,
        title: str,
        genre: str,
        chapter_count: int,
        estimated_hours: float,
        min_tier: str = "basic",
        play_count: int = 0,
        status: GameStatus = GameStatus.DRAFT,
    ) -> None:
        super().__init__(
            game_id=game_id,
            title=title,
            genre=genre,
            min_tier=min_tier,
            play_count=play_count,
            status=status,
        )
        self.chapter_count = chapter_count
        self.estimated_hours = estimated_hours

    # Oyundaki toplam bölüm sayısını döndürür
    @property
    def chapter_count(self) -> int:
        return self._chapter_count

    # Bölüm sayısını en az 1 olacak şekilde doğrular
    @chapter_count.setter
    def chapter_count(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise InvalidGameDataError(
                "chapter_count", "Bölüm sayısı en az 1 olan bir tam sayı olmalıdır"
            )
        self._chapter_count = value

    # Tahmini toplam oynanış süresini saat cinsinden döndürür
    @property
    def estimated_hours(self) -> float:
        return self._estimated_hours

    # Tahmini oynanış süresini pozitif sayı olarak doğrular
    @estimated_hours.setter
    def estimated_hours(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise InvalidGameDataError(
                "estimated_hours", "Tahmini oynanış süresi 0'dan büyük olmalıdır"
            )
        self._estimated_hours = round(float(value), 2)

    # Tekil bulut sanal makinesi için donanım ve kayıt alanı gereksinimini hesaplar
    def calculate_resource_requirement(self) -> dict[str, Any]:
        tier_bonus = 2 if self.min_tier != "basic" else 0
        cpu_cores = 4 + tier_bonus
        ram_gb = 8 + (tier_bonus * 4)
        storage_gb = 25 + (self._chapter_count * 2)
        return {
            "instance_mode": "dedicated_single",
            "cpu_cores": cpu_cores,
            "ram_gb": ram_gb,
            "gpu_profile": "RTX-Standard" if self.min_tier == "basic" else "RTX-Ultra",
            "storage_gb": storage_gb,
            "network_bandwidth_mbps": 25,
        }

    # Tek oyunculu oyunun platform uyumluluk özetini döndürür
    def get_compatibility_summary(self) -> str:
        return (
            f"[Tek Oyunculu] {self.title} | {self._chapter_count} Bölüm | "
            f"~{self._estimated_hours} Saat | Paket: {self.min_tier.upper()}"
        )

    # Bölüm başına düşen ortalama oynanış süresini dakika cinsinden hesaplar
    def estimate_average_chapter_minutes(self) -> float:
        total_minutes = self._estimated_hours * 60.0
        return round(total_minutes / self._chapter_count, 1)

    # Tek oyunculu oyun nesnesini sözlük yapısına dönüştürür
    def to_dict(self) -> dict[str, Any]:
        data = super().to_dict()
        data["chapter_count"] = self._chapter_count
        data["estimated_hours"] = self._estimated_hours
        return data

    # Sözlük verisinden SinglePlayerGame nesnesi üretir
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SinglePlayerGame":
        if not isinstance(data, dict):
            raise InvalidGameDataError("data", "Sözlük formatında veri bekleniyor")
        for key in ("game_id", "title", "genre", "chapter_count", "estimated_hours"):
            if key not in data:
                raise InvalidGameDataError(key, "Zorunlu alan eksik")
        return cls(
            game_id=data["game_id"],
            title=data["title"],
            genre=data["genre"],
            chapter_count=data["chapter_count"],
            estimated_hours=data["estimated_hours"],
            min_tier=data.get("min_tier", "basic"),
            play_count=data.get("play_count", 0),
            status=cls._parse_status(data.get("status", GameStatus.DRAFT)),
        )


# Çok oyunculu çevrimiçi lobi ve eşleşme oyunlarını temsil eden alt sınıf
class MultiplayerGame(GameBase):
    # Çok oyunculu oyun özelliklerini doğrulayarak nesneyi başlatır
    def __init__(
        self,
        game_id: str,
        title: str,
        genre: str,
        max_players: int,
        supports_crossplay: bool = True,
        min_tier: str = "basic",
        play_count: int = 0,
        status: GameStatus = GameStatus.DRAFT,
    ) -> None:
        super().__init__(
            game_id=game_id,
            title=title,
            genre=genre,
            min_tier=min_tier,
            play_count=play_count,
            status=status,
        )
        self.max_players = max_players
        self.supports_crossplay = supports_crossplay

    # Bir oturumdaki en fazla oyuncu kapasitesini döndürür
    @property
    def max_players(self) -> int:
        return self._max_players

    # En fazla oyuncu sayısını 2 ile 256 aralığında doğrular
    @max_players.setter
    def max_players(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or not (2 <= value <= 256):
            raise InvalidGameDataError(
                "max_players", "Maksimum oyuncu sayısı 2 ile 256 arasında olmalıdır"
            )
        self._max_players = value

    # Çapraz platform desteğinin aktif olup olmadığını döndürür
    @property
    def supports_crossplay(self) -> bool:
        return self._supports_crossplay

    # Çapraz platform desteğini yalnızca mantıksal değer olarak doğrular
    @supports_crossplay.setter
    def supports_crossplay(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise InvalidGameDataError(
                "supports_crossplay", "Çapraz platform değeri True veya False olmalıdır"
            )
        self._supports_crossplay = value

    # Oyuncu kapasitesi ve çapraz platform yüküne göre sunucu kaynağını hesaplar
    def calculate_resource_requirement(self) -> dict[str, Any]:
        scale_factor = max(1, self._max_players // 16)
        crossplay_overhead = 15 if self._supports_crossplay else 0
        return {
            "instance_mode": "multiplayer_cluster",
            "cpu_cores": 4 + (scale_factor * 2),
            "ram_gb": 12 + (scale_factor * 4),
            "gpu_profile": "RTX-Competitive",
            "network_bandwidth_mbps": 40 + (self._max_players * 2) + crossplay_overhead,
            "tick_rate_hz": 128 if self.min_tier != "basic" else 64,
        }

    # Çok oyunculu oyunun lobi ve çapraz platform özetini döndürür
    def get_compatibility_summary(self) -> str:
        crossplay_text = "Açık" if self._supports_crossplay else "Kapalı"
        return (
            f"[Çok Oyunculu] {self.title} | Maks. {self._max_players} Oyuncu | "
            f"Crossplay: {crossplay_text} | Paket: {self.min_tier.upper()}"
        )

    # Verilen takım boyutuna göre lobiye sığacak tam takım sayısını hesaplar
    def calculate_lobby_slots(self, party_size: int) -> int:
        if isinstance(party_size, bool) or not isinstance(party_size, int) or party_size < 1:
            raise InvalidGameDataError(
                "party_size", "Takım boyutu en az 1 olan tam sayı olmalıdır"
            )
        if party_size > self._max_players:
            raise InvalidGameDataError(
                "party_size", "Takım boyutu maksimum oyuncu kapasitesini aşamaz"
            )
        return self._max_players // party_size

    # Çok oyunculu oyun nesnesini sözlük yapısına dönüştürür
    def to_dict(self) -> dict[str, Any]:
        data = super().to_dict()
        data["max_players"] = self._max_players
        data["supports_crossplay"] = self._supports_crossplay
        return data

    # Sözlük verisinden MultiplayerGame nesnesi üretir
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MultiplayerGame":
        if not isinstance(data, dict):
            raise InvalidGameDataError("data", "Sözlük formatında veri bekleniyor")
        for key in ("game_id", "title", "genre", "max_players"):
            if key not in data:
                raise InvalidGameDataError(key, "Zorunlu alan eksik")
        return cls(
            game_id=data["game_id"],
            title=data["title"],
            genre=data["genre"],
            max_players=data["max_players"],
            supports_crossplay=data.get("supports_crossplay", True),
            min_tier=data.get("min_tier", "basic"),
            play_count=data.get("play_count", 0),
            status=cls._parse_status(data.get("status", GameStatus.DRAFT)),
        )


# Sanal gerçeklik başlığı ve yüksek kare hızı gerektiren oyunları temsil eden alt sınıf
class VirtualRealityGame(GameBase):
    SUPPORTED_HEADSETS: tuple[str, ...] = (
        "meta_quest_3",
        "psvr2",
        "valve_index",
        "htc_vive_pro",
        "apple_vision_pro",
    )
    ALLOWED_FPS: tuple[int, ...] = (72, 90, 120, 144)

    # Sanal gerçeklik oyun özelliklerini doğrulayarak nesneyi başlatır
    def __init__(
        self,
        game_id: str,
        title: str,
        genre: str,
        required_headset: str,
        min_fps: int = 90,
        min_tier: str = "premium",
        play_count: int = 0,
        status: GameStatus = GameStatus.DRAFT,
    ) -> None:
        super().__init__(
            game_id=game_id,
            title=title,
            genre=genre,
            min_tier=min_tier,
            play_count=play_count,
            status=status,
        )
        self.required_headset = required_headset
        self.min_fps = min_fps

    # Gerekli sanal gerçeklik gözlüğü modelini döndürür
    @property
    def required_headset(self) -> str:
        return self._required_headset

    # Gözlük modelini desteklenen donanımlar listesine göre doğrular
    @required_headset.setter
    def required_headset(self, value: str) -> None:
        if not isinstance(value, str):
            raise InvalidGameDataError("required_headset", "Gözlük modeli metin olmalıdır")
        cleaned = value.strip().lower()
        if cleaned not in self.SUPPORTED_HEADSETS:
            allowed = ", ".join(self.SUPPORTED_HEADSETS)
            raise InvalidGameDataError(
                "required_headset",
                f"Desteklenmeyen gözlük: '{value}'. Geçerliler: {allowed}",
            )
        self._required_headset = cleaned

    # Minimum hedef kare hızını (FPS) döndürür
    @property
    def min_fps(self) -> int:
        return self._min_fps

    # Minimum FPS değerini izin verilen tazeleme hızlarına göre doğrular
    @min_fps.setter
    def min_fps(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value not in self.ALLOWED_FPS:
            raise InvalidGameDataError(
                "min_fps",
                f"Minimum FPS değeri {self.ALLOWED_FPS} seçeneklerinden biri olmalıdır",
            )
        self._min_fps = value

    # Yüksek kare hızı ve düşük hareket gecikmesi için GPU/VR kaynağını hesaplar
    def calculate_resource_requirement(self) -> dict[str, Any]:
        fps_multiplier = 2 if self._min_fps >= 120 else 1
        max_latency_ms = 12 if self._min_fps >= 120 else 18
        return {
            "instance_mode": "vr_low_latency",
            "cpu_cores": 8 * fps_multiplier,
            "ram_gb": 16 * fps_multiplier,
            "gpu_profile": "RTX-VR-Pro",
            "network_bandwidth_mbps": 80 + (self._min_fps // 2),
            "target_fps": self._min_fps,
            "max_motion_latency_ms": max_latency_ms,
        }

    # Sanal gerçeklik oyununun gözlük ve tazeleme hızı özetini döndürür
    def get_compatibility_summary(self) -> str:
        return (
            f"[VR] {self.title} | Gözlük: {self._required_headset} | "
            f"Min. {self._min_fps} FPS | Paket: {self.min_tier.upper()}"
        )

    # Oyunun 120 FPS ve üzeri yüksek tazeleme modunda çalışıp çalışmadığını döndürür
    def is_high_refresh_mode(self) -> bool:
        return self._min_fps >= 120

    # Sanal gerçeklik oyun nesnesini sözlük yapısına dönüştürür
    def to_dict(self) -> dict[str, Any]:
        data = super().to_dict()
        data["required_headset"] = self._required_headset
        data["min_fps"] = self._min_fps
        return data

    # Sözlük verisinden VirtualRealityGame nesnesi üretir
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VirtualRealityGame":
        if not isinstance(data, dict):
            raise InvalidGameDataError("data", "Sözlük formatında veri bekleniyor")
        for key in ("game_id", "title", "genre", "required_headset"):
            if key not in data:
                raise InvalidGameDataError(key, "Zorunlu alan eksik")
        return cls(
            game_id=data["game_id"],
            title=data["title"],
            genre=data["genre"],
            required_headset=data["required_headset"],
            min_fps=data.get("min_fps", 90),
            min_tier=data.get("min_tier", "premium"),
            play_count=data.get("play_count", 0),
            status=cls._parse_status(data.get("status", GameStatus.DRAFT)),
        )


# Katalog iş kurallarını, erişim kontrolünü ve kaynak hesaplamalarını yöneten servis sınıfı
class CatalogService:
    TIER_HIERARCHY: dict[str, int] = {
        "basic": 1,
        "premium": 2,
        "family": 3,
    }

    # Katalog servisini verilen depo veya yeni bir boş depo ile başlatır
    def __init__(self, repository: CatalogRepository | None = None) -> None:
        if repository is not None and not isinstance(repository, CatalogRepository):
            raise InvalidGameDataError(
                "repository", "CatalogRepository örneği bekleniyor"
            )
        self._repository = repository if repository is not None else CatalogRepository()

    # Servisin kullandığı katalog deposunu döndürür
    @property
    def repository(self) -> CatalogRepository:
        return self._repository

    # Yeni bir oyunu doğrulayarak katalog deposuna kaydeder
    def register_game(self, game: GameBase) -> GameBase:
        return self._repository.add(game)

    # Belirtilen oyunu yayına alır
    def publish_game(self, game_id: str) -> GameBase:
        game = self._repository.get_by_id(game_id)
        game.status = GameStatus.PUBLISHED
        return game

    # Belirtilen oyunu bakım moduna geçirir
    def set_maintenance(self, game_id: str) -> GameBase:
        game = self._repository.get_by_id(game_id)
        game.status = GameStatus.MAINTENANCE
        return game

    # Belirtilen oyunu katalogdan kalıcı olarak kaldırılmış durumuna çeker
    def remove_game(self, game_id: str) -> GameBase:
        game = self._repository.get_by_id(game_id)
        game.status = GameStatus.REMOVED
        return game

    # Kullanıcının paket seviyesine göre oyuna erişip erişemeyeceğini kontrol eder
    def can_user_access(self, game_id: str, user_tier: str) -> bool:
        user_rank = self._validate_tier_rank(user_tier)
        game = self._repository.get_by_id(game_id)
        if not game.is_playable():
            return False
        required_rank = self.TIER_HIERARCHY[game.min_tier]
        return user_rank >= required_rank

    # Yayın ve abonelik kurallarını denetleyerek oyun oturumu başlatır
    def launch_session(self, game_id: str, user_tier: str = "basic") -> dict[str, Any]:
        user_rank = self._validate_tier_rank(user_tier)
        game = self._repository.get_by_id(game_id)
        if not game.is_playable():
            raise GameNotPlayableError(game.game_id, game.status.value)
        required_rank = self.TIER_HIERARCHY[game.min_tier]
        if user_rank < required_rank:
            raise InvalidTierError(user_tier, (game.min_tier, "family"))
        updated_plays = game.increment_play_count()
        resources = game.calculate_resource_requirement()
        return {
            "game_id": game.game_id,
            "title": game.title,
            "game_type": game.__class__.__name__,
            "user_tier": user_tier.strip().lower(),
            "play_count": updated_plays,
            "allocated_resources": resources,
        }

    # Farklı oyun türleri için toplam sunucu kaynak gereksinimini çok biçimli hesaplar
    def calculate_total_resource_footprint(
        self, only_published: bool = True
    ) -> dict[str, Any]:
        games = (
            self._repository.filter_by_status(GameStatus.PUBLISHED)
            if only_published
            else self._repository.list_all()
        )
        total_cpu = 0
        total_ram = 0
        total_bandwidth = 0
        by_type: dict[str, int] = {}
        for game in games:
            req = game.calculate_resource_requirement()
            total_cpu += req["cpu_cores"]
            total_ram += req["ram_gb"]
            total_bandwidth += req["network_bandwidth_mbps"]
            type_name = game.__class__.__name__
            by_type[type_name] = by_type.get(type_name, 0) + 1
        return {
            "evaluated_games": len(games),
            "total_cpu_cores": total_cpu,
            "total_ram_gb": total_ram,
            "total_bandwidth_mbps": total_bandwidth,
            "breakdown_by_type": by_type,
        }

    # Oyun başlığında büyük-küçük harf duyarsız kelime araması yapar
    def search_by_title(self, keyword: str) -> list[GameBase]:
        if not isinstance(keyword, str) or not keyword.strip():
            raise InvalidGameDataError("keyword", "Arama kelimesi boş olamaz")
        query = keyword.strip().lower()
        return [
            game
            for game in self._repository.list_all()
            if query in game.title.lower()
        ]

    # Oynanma sayısına göre en popüler oyunları azalan sırada döndürür
    def get_popular_games(
        self, limit: int = 5, only_published: bool = True
    ) -> list[GameBase]:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise InvalidGameDataError("limit", "Liste sınırı en az 1 olmalıdır")
        pool = (
            self._repository.filter_by_status(GameStatus.PUBLISHED)
            if only_published
            else self._repository.list_all()
        )
        ranked = sorted(pool, key=lambda g: g.play_count, reverse=True)
        return ranked[:limit]

    # Katalogdaki oyunların durum, tür ve toplam oynanma özetini üretir
    def get_catalog_summary(self) -> dict[str, Any]:
        all_games = self._repository.list_all()
        total_plays = sum(game.play_count for game in all_games)
        return {
            "total_games": len(all_games),
            "status_counts": self._repository.count_by_status(),
            "total_play_count": total_plays,
            "resource_footprint": self.calculate_total_resource_footprint(
                only_published=True
            ),
        }

    # Abonelik paket adını doğrulayıp yetki seviyesi puanını döndürür
    @classmethod
    def _validate_tier_rank(cls, tier: str) -> int:
        if not isinstance(tier, str):
            raise InvalidTierError(str(tier), GameBase.VALID_TIERS)
        cleaned = tier.strip().lower()
        if cleaned not in cls.TIER_HIERARCHY:
            raise InvalidTierError(cleaned, GameBase.VALID_TIERS)
        return cls.TIER_HIERARCHY[cleaned]