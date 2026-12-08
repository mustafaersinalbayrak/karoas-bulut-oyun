import tempfile
from pathlib import Path

from app.modules.module_2.base import GameSessionBase, SessionStatus
from app.modules.module_2.exceptions import (
    ConcurrentSessionError,
    InvalidSessionStateError,
    SessionNotFoundError,
    SessionValidationError,
)
from app.modules.module_2.implementations import (
    HighQualitySession,
    LowLatencySession,
    SessionService,
    StandardSession,
)
from app.modules.module_2.repository import SessionRepository


# Bölüm başlıklarını terminalde düzenli biçimde yazdırır.
def print_section(title: str) -> None:
    print(f"\n{'=' * 65}")
    print(f"  {title}")
    print(f"{'=' * 65}")


# Modül 2'nin tüm özelliklerini tekil olarak çalıştıran ana demo fonksiyonu.
def run_demo() -> None:
    repo = SessionRepository()
    service = SessionService(repository=repo, max_concurrent_per_player=1)

    print_section("1. FARKLI OTURUM TÜRLERİNİN OLUŞTURULMASI VE BAŞLATILMASI")
    s1 = StandardSession(
        session_id="SES-1001",
        player_id="PLR-01",
        game_id="GM-101",
        resolution="1080p",
    )
    s2 = HighQualitySession(
        session_id="SES-1002",
        player_id="PLR-02",
        game_id="GM-202",
        bitrate_mbps=60,
        hdr_enabled=True,
    )
    s3 = LowLatencySession.create_queued_session(
        player_id="PLR-03",
        game_id="GM-303",
        target_latency_ms=12,
        edge_region="tr-istanbul",
    )

    for item in (s1, s2, s3):
        started = service.start_session(item)
        print(f"Başlatıldı -> {started}")

    print(f"Anlık eş zamanlı aktif oturum sayısı: {service.get_concurrent_session_count()}")

    print_section("2. DURUM GEÇİŞLERİ (RUNNING -> PAUSED -> RUNNING -> FINISHED)")
    service.pause_session(s1.session_id)
    print(f"{s1.session_id} duraklatıldı. Durum: {s1.status.value} (Duraklatma sayısı: {s1.pause_count})")

    service.resume_session(s1.session_id)
    print(f"{s1.session_id} sürdürüldü. Durum: {s1.status.value}")

    service.extend_session_duration(s2.session_id, 15)
    summary_1 = service.finish_session(s1.session_id, played_minutes=45)
    summary_2 = service.finish_session(s2.session_id, played_minutes=50)
    summary_3 = service.finish_session(s3.session_id, played_minutes=30)

    for summary in (summary_1, summary_2, summary_3):
        print(
            f"Tamamlandı -> {summary['session_id']} | Süre: {summary['formatted_duration']} "
            f"| Maliyet: {summary['server_cost']} TL"
        )

    print_section("3. ÇOK BİÇİMLİLİK (POLYMORPHISM) ÖRNEKLERİ")
    mixed_sessions: list[GameSessionBase] = [s1, s2, s3]
    total_cost = service.calculate_total_server_cost(mixed_sessions)
    print(f"[Çok Biçimlilik #1] Karışık oturum listesi toplam sunucu maliyeti: {total_cost} TL")

    print("[Çok Biçimlilik #2] Oturum bazlı bant genişliği ve yayın profilleri:")
    for item in mixed_sessions:
        bw = service.estimate_bandwidth(item)
        print(
            f"  - {bw['session_type']} ({bw['profile']}): "
            f"{bw['estimated_mbps']} Mbps | Çözünürlük: {bw['stream_config']['resolution']}"
        )

    print("[Çok Biçimlilik #3] Kalite profili bazlı platform raporu:")
    for profile, stats in service.generate_quality_report().items():
        print(f"  - {profile}: {stats}")

    print_section("4. REPOSITORY FİLTRELERİ VE JSON KAYDET / YÜKLE")
    print(f"PLR-01 geçmişi: {service.get_player_session_history('PLR-01')}")
    print(f"PLR-02 toplam süre: {service.get_player_total_playtime('PLR-02')}")
    print(f"Tamamlanan oturum sayısı: {len(repo.filter_by_status(SessionStatus.FINISHED))}")

    with tempfile.TemporaryDirectory() as tmp_dir:
        json_file = Path(tmp_dir) / "sessions_backup.json"
        saved = service.export_sessions(str(json_file))
        new_repo = SessionRepository()
        loaded = new_repo.load_from_json(json_file)
        print(f"JSON yedekleme testi: {saved} kayıt yazıldı, yeni depoya {loaded} kayıt yüklendi.")

    print_section("5. HATA YÖNETİMİ (EXCEPTION HANDLING) TESTİ")
    try:
        StandardSession("SES-ERR", "PLR-01", "GM-101", duration_minutes=-10)
    except SessionValidationError as exc:
        print(f"Yakalandı (Doğrulama): {exc}")

    try:
        service.pause_session(s1.session_id)
    except InvalidSessionStateError as exc:
        print(f"Yakalandı (Durum Geçişi): {exc}")

    try:
        active_a = StandardSession("SES-CONC-1", "PLR-99", "GM-101")
        active_b = LowLatencySession("SES-CONC-2", "PLR-99", "GM-102")
        service.start_session(active_a)
        service.start_session(active_b)
    except ConcurrentSessionError as exc:
        print(f"Yakalandı (Eş Zamanlı Oturum): {exc}")

    try:
        repo.get_by_id("SES-YOK")
    except SessionNotFoundError as exc:
        print(f"Yakalandı (Kayıt Bulunamadı): {exc}")


if __name__ == "__main__":
    run_demo()
