from pathlib import Path
import tempfile

from app.modules.module_1.base import GameBase, GameStatus
from app.modules.module_1.exceptions import (
    CatalogError,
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


# Örnek oyun nesnelerini oluşturup katalog servisine kaydeden yardımcı fonksiyon
def seed_sample_catalog(service: CatalogService) -> list[GameBase]:
    sample_games: list[GameBase] = [
        SinglePlayerGame(
            game_id="sp-witcher-01",
            title="The Witcher 3: Wild Hunt",
            genre="rpg",
            chapter_count=36,
            estimated_hours=52.5,
            min_tier="basic",
        ),
        MultiplayerGame(
            game_id="mp-valorant-02",
            title="Valorant Cloud Arena",
            genre="fps",
            max_players=10,
            supports_crossplay=False,
            min_tier="basic",
        ),
        VirtualRealityGame(
            game_id="vr-alyx-03",
            title="Half-Life: Alyx",
            genre="action",
            required_headset="valve_index",
            min_fps=120,
            min_tier="premium",
        ),
    ]
    for game in sample_games:
        service.register_game(game)
    return sample_games


# Çok biçimlilik ile oyun uyumluluk ve kaynak gereksinimlerini yazdıran fonksiyon
def demonstrate_polymorphism(games: list[GameBase]) -> None:
    print("\n--- 1. Çok Biçimlilik (Polymorphism) ve Kaynak Hesabı ---")
    for game in games:
        resources = game.calculate_resource_requirement()
        print(game.get_compatibility_summary())
        print(
            f"   -> Mod: {resources['instance_mode']} | "
            f"CPU: {resources['cpu_cores']} çekirdek | "
            f"RAM: {resources['ram_gb']} GB | "
            f"Ağ: {resources['network_bandwidth_mbps']} Mbps"
        )


# Yayın durumu geçişlerini ve paket bazlı oturum başlatma akışını gösteren fonksiyon
def demonstrate_lifecycle_and_sessions(service: CatalogService) -> None:
    print("\n--- 2. Yayın Durumu ve Oturum Başlatma Akışı ---")
    service.publish_game("sp-witcher-01")
    service.publish_game("mp-valorant-02")
    service.publish_game("vr-alyx-03")

    session_1 = service.launch_session("sp-witcher-01", user_tier="basic")
    session_2 = service.launch_session("vr-alyx-03", user_tier="premium")
    print(f"Başlatıldı: {session_1['title']} (Toplam oynanma: {session_1['play_count']})")
    print(f"Başlatıldı: {session_2['title']} (Toplam oynanma: {session_2['play_count']})")

    footprint = service.calculate_total_resource_footprint(only_published=True)
    print(
        f"Yayındaki {footprint['evaluated_games']} oyunun toplam kaynağı -> "
        f"CPU: {footprint['total_cpu_cores']} | RAM: {footprint['total_ram_gb']} GB"
    )


# Kataloğu JSON dosyasına kaydedip yeni bir depoya geri yükleyen fonksiyon
def demonstrate_json_persistence(repository: CatalogRepository) -> None:
    print("\n--- 3. JSON Kalıcılık (Kaydet ve Geri Yükle) ---")
    with tempfile.TemporaryDirectory() as temp_dir:
        backup_path = Path(temp_dir) / "catalog_backup.json"
        repository.save_to_json(backup_path)

        restored_repo = CatalogRepository()
        loaded_count = restored_repo.load_from_json(backup_path)
        print(f"JSON yedekten geri yüklenen oyun sayısı: {loaded_count}")


# Kapsülleme ve iş kuralı ihlallerinde özel istisnaların yakalanmasını gösteren fonksiyon
def demonstrate_exception_handling(service: CatalogService) -> None:
    print("\n--- 4. Özel İstisna (Exception) Kontrolleri ---")
    try:
        SinglePlayerGame("bad", "A", "rpg", chapter_count=0, estimated_hours=-5)
    except InvalidGameDataError as exc:
        print(f"[Yakalandı] Geçersiz veri: {exc}")

    try:
        service.launch_session("vr-alyx-03", user_tier="basic")
    except InvalidTierError as exc:
        print(f"[Yakalandı] Yetersiz paket: {exc}")

    service.set_maintenance("mp-valorant-02")
    try:
        service.launch_session("mp-valorant-02", user_tier="family")
    except GameNotPlayableError as exc:
        print(f"[Yakalandı] Oynanamaz durum: {exc}")

    service.remove_game("mp-valorant-02")
    try:
        service.publish_game("mp-valorant-02")
    except InvalidGameStateError as exc:
        print(f"[Yakalandı] Geçersiz durum geçişi: {exc}")


# Katalog modülünün tüm yeteneklerini uçtan uca çalıştıran ana demo fonksiyonu
def run_demo() -> None:
    print("=== BULUT OYUN PLATFORMU - MODÜL 1 (OYUN KATALOĞU) DEMO ===")
    repository = CatalogRepository()
    service = CatalogService(repository)

    try:
        games = seed_sample_catalog(service)
        demonstrate_polymorphism(games)
        demonstrate_lifecycle_and_sessions(service)
        demonstrate_json_persistence(repository)
        demonstrate_exception_handling(service)
        summary = service.get_catalog_summary()
        print(f"\nDemo tamamlandı. Katalog özeti: {summary['status_counts']}")
    except CatalogError as exc:
        print(f"Beklenmeyen katalog hatası: {exc}")


if __name__ == "__main__":
    run_demo()