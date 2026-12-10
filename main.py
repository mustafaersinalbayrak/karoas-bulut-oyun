from typing import Any

from app.modules.module_2.implementations import (
    HighQualitySession,
    LowLatencySession,
    SessionService,
    StandardSession,
)
from app.modules.module_2.repository import SessionRepository


# Modül 2 entegrasyon adımlarını (Adım 2, 3 ve 4) çalıştıran fonksiyon.
def run_module_2_integration(
    catalog_service: Any | None = None,
    subscription_service: Any | None = None,
    achievement_service: Any | None = None,
    player_id: str = "PLR-01",
    game_id: str = "GM-01",
) -> dict[str, Any]:
    session_repo = SessionRepository()
    session_service = SessionService(repository=session_repo, max_concurrent_per_player=1)

    cloud_session = HighQualitySession(
        session_id="SES-MAIN-01",
        player_id=player_id,
        game_id=game_id,
        bitrate_mbps=50,
        hdr_enabled=True,
    )

    session_service.start_session(
        cloud_session,
        catalog_service=catalog_service,
        subscription_service=subscription_service,
    )
    print(f"[Adım 2] Oturum başlatıldı: {cloud_session}")

    session_service.pause_session(cloud_session.session_id)
    session_service.resume_session(cloud_session.session_id)

    summary = session_service.finish_session(
        session_id=cloud_session.session_id,
        played_minutes=45,
        subscription_service=subscription_service,
        achievement_service=achievement_service,
    )
    print(
        f"[Adım 3-4] Oturum tamamlandı | Süre: {summary['formatted_duration']} "
        f"| Maliyet: {summary['server_cost']} TL "
        f"| Kalan Abonelik Süresi: {summary['remaining_minutes']} "
        f"| Açılan Başarımlar: {summary['unlocked_achievements']}"
    )

    preview_sessions = [
        StandardSession("SES-MAIN-02", player_id, game_id, duration_minutes=30, resolution="1080p"),
        cloud_session,
        LowLatencySession("SES-MAIN-03", player_id, game_id, duration_minutes=20, target_latency_ms=12),
    ]
    total_cost = session_service.calculate_total_server_cost(preview_sessions)
    print(f"[Modül 2 Özet] Örnek oturumlar toplam sunucu maliyeti: {total_cost} TL")

    return summary


# Ekip modüllerini sırayla bağlayarak ana platform senaryosunu çalıştırır.
def main() -> None:
    print("=== KAROAS BULUT OYUN PLATFORMU — ENTEGRASYON SENARYOSU ===")
    catalog_service = None
    subscription_service = None
    achievement_service = None

    run_module_2_integration(
        catalog_service=catalog_service,
        subscription_service=subscription_service,
        achievement_service=achievement_service,
        player_id="PLR-01",
        game_id="GM-01",
    )


if __name__ == "__main__":
    main()
