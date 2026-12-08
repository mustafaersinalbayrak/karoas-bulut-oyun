from app.modules.module_3.base import SubscriptionStatus
from app.modules.module_3.exceptions import (
    InsufficientMinutesError,
    InvalidSubscriptionDataError,
    InvalidSubscriptionStateError,
    SubscriptionNotFoundError,
)
from app.modules.module_3.implementations import SubscriptionService
from app.modules.module_3.repository import SubscriptionRepository


# Demo çıktısında okunabilir bölüm başlığı yazdırır
def _print_header(title: str) -> None:
    print(f"\n{'=' * 60}")
    print(f" {title}")
    print(f"{'=' * 60}")


# Abonelik modülünün tüm iş kurallarını ve hata senaryolarını uçtan uca çalıştırır
def run_demo() -> dict:
    repo = SubscriptionRepository()
    service = SubscriptionService(repository=repo)

    _print_header("1. ABONELİK PAKETLERİNİN OLUŞTURULMASI")
    sub_basic = service.create_basic_subscription(
        subscription_id="SUB-301",
        player_id="PLR-1001",
        student_discount_rate=0.20,
        ad_supported=True,
    )
    sub_premium = service.create_premium_subscription(
        subscription_id="SUB-302",
        player_id="PLR-1002",
        max_resolution="4K",
        max_fps=120,
        priority_level=1,
        loyalty_months=4,
    )
    sub_family = service.create_family_subscription(
        subscription_id="SUB-303",
        player_id="PLR-1003",
        max_members=4,
        per_member_minute_limit=900,
        member_ids=["PLR-1004", "PLR-1005"],
    )
    sub_temp = service.create_basic_subscription(
        subscription_id="SUB-304",
        player_id="PLR-1006",
        ad_supported=False,
        start_as_active=True,
    )

    for sub in repo.get_all():
        limits = sub.get_plan_limits()
        print(
            f"- {sub.subscription_id} ({limits['plan_type'].upper()}) | "
            f"Oyuncu: {sub.player_id} | Durum: {sub.status.value} | "
            f"Net Ücret: {sub.calculate_effective_fee()} TL | Kalan: {sub.remaining_minutes} dk"
        )

    _print_header("2. PAKETE ÖZEL İŞLEMLER VE PROMOSYON UYGULAMA")
    basic_after_bonus = sub_basic.apply_weekend_bonus(60)
    new_storage_gb = sub_premium.upgrade_cloud_storage(150)
    family_members = sub_family.add_member("PLR-1007")
    service.register_promo_code("KAROAS25", discount_rate=0.25, bonus_minutes=90)
    promo_result = service.apply_promo_code("SUB-301", "KAROAS25")
    service.activate_subscription("SUB-301")

    print(f"- SUB-301 hafta sonu bonusu sonrası dakika: {basic_after_bonus} dk")
    print(f"- SUB-302 yeni bulut kayıt alanı: {new_storage_gb} GB")
    print(f"- SUB-303 güncel alt üyeler: {', '.join(family_members)}")
    print(
        f"- Promosyon ({promo_result['applied_code']}) sonrası SUB-301 net ücret: "
        f"{promo_result['new_effective_fee']} TL | Kalan: {promo_result['remaining_minutes']} dk"
    )

    _print_header("3. OTURUM YETKİLENDİRME, KULLANIM VE EK DAKİKA YÜKLEME")
    auth_family = service.authorize_player_session("PLR-1004", 150)
    usage_family = service.record_session_usage("SUB-303", "PLR-1004", 150)
    auth_denied = service.authorize_player_session("PLR-1001", 240)
    topup_result = service.top_up_minutes("SUB-301", extra_minutes=120, unit_price_per_hour=20.0)

    print(f"- PLR-1004 (Aile üyesi) 150 dk yetki: {auth_family['authorized']}")
    print(
        f"- SUB-303 kullanım sonrası kalan: {usage_family['remaining_minutes']} dk | "
        f"Düşük bakiye uyarısı: {usage_family['low_balance_warning']}"
    )
    print(f"- PLR-1001 240 dk yetki: {auth_denied['authorized']} (Neden: {auth_denied['reason']})")
    print(
        f"- SUB-301 +{topup_result['added_minutes']} dk yüklendi | "
        f"Ücret: {topup_result['charged_amount']} TL | Güncel bakiye: {topup_result['remaining_minutes']} dk"
    )

    _print_header("4. PAKET YÜKSELTME, DURUM GEÇİŞLERİ VE TOPLU YENİLEME")
    upgrade_result = service.upgrade_to_premium(
        subscription_id="SUB-301",
        max_resolution="4K",
        max_fps=240,
        priority_level=2,
    )
    service.suspend_subscription(sub_temp.subscription_id, reason="ödeme gecikmesi")
    service.activate_subscription(sub_temp.subscription_id)
    service.cancel_subscription(sub_temp.subscription_id, reason="kullanıcı talebi")
    billing_result = service.run_bulk_billing_cycle()

    print(
        f"- SUB-301 Premium yükseltme | Mahsup: {upgrade_result['prorated_credit']} TL | "
        f"Net fark: {upgrade_result['net_upgrade_charge']} TL | Bakiye: {upgrade_result['remaining_minutes']} dk"
    )
    print(f"- SUB-304 son durumu: {repo.get_by_id('SUB-304').status.value}")
    print(
        f"- Toplu yenileme tamamlandı | Yenilenen adet: {billing_result['renewed_count']} | "
        f"Toplam tahsilat: {billing_result['total_collected_revenue']} TL"
    )

    _print_header("5. DEPO FİLTRELEME, SAYFALAMA VE YEDEKLEME")
    active_premiums = repo.search(status=SubscriptionStatus.ACTIVE, plan_type="premium")
    page_data = repo.paginate(page=1, page_size=2, sort_by="effective_fee", descending=True)
    exported_records = repo.export_all()
    backup_repo = SubscriptionRepository()
    restored_count = backup_repo.import_records(exported_records)

    print(f"- Aktif Premium abonelik sayısı: {len(active_premiums)}")
    print(
        f"- En pahalı 2 abonelik (Sayfa {page_data['page']}/{page_data['total_pages']}): "
        f"{[item.subscription_id for item in page_data['items']]}"
    )
    print(f"- Dışa aktarılan ve yedek depoya yüklenen kayıt sayısı: {restored_count}")

    _print_header("6. ÖZEL İSTİSNA VE HATA SENARYOLARI DOĞRULAMASI")
    try:
        service.apply_promo_code("SUB-301", "KAROAS25")
    except InvalidSubscriptionDataError as err:
        print(f"- Tekrar promosyon engellendi: {err}")

    try:
        service.activate_subscription("SUB-304")
    except InvalidSubscriptionStateError as err:
        print(f"- İptal sonrası aktivasyon engellendi: {err}")

    try:
        service.record_session_usage("SUB-302", "PLR-1002", 99999)
    except InsufficientMinutesError as err:
        print(f"- Yetersiz bakiye engellendi: {err}")

    try:
        repo.get_by_id("SUB-999")
    except SubscriptionNotFoundError as err:
        print(f"- Kayıtsız abonelik sorgusu yakalandı: {err}")

    _print_header("7. YÖNETİCİ RAPORU VE DENETİM GÜNLÜĞÜ ÖZETİ")
    report = service.generate_executive_report()
    audit_logs = service.get_audit_logs()

    print(f"- Toplam abonelik: {report['summary']['total_subscriptions']}")
    print(f"- Aktif/Deneme sayısı: {report['summary']['active_or_trial_count']}")
    print(f"- Aylık beklenen gelir: {report['summary']['total_effective_revenue']} TL")
    print(f"- Kaydedilen toplam işlem hacmi: {report['recorded_transaction_volume']} TL")
    print(f"- Durum dağılımı: {report['status_distribution']}")
    print(f"- Toplam denetim kaydı (audit log): {len(audit_logs)}")

    return report


if __name__ == "__main__":
    run_demo()