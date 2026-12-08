# Oyun katalog modülü için temel istisna sınıfı
class CatalogError(Exception):
    # Temel katalog hatasını mesaj ile başlatır
    def __init__(self, message: str) -> None:
        super().__init__(message)


# Geçersiz oyun kimliği veya alan formatı hatası
class InvalidGameDataError(CatalogError):
    # Geçersiz veri hatasını alan adı ve detay ile oluşturur
    def __init__(self, field_name: str, reason: str) -> None:
        self.field_name = field_name
        self.reason = reason
        super().__init__(f"Geçersiz oyun verisi ({field_name}): {reason}")


# Katalogda aranan oyunun bulunamaması hatası
class GameNotFoundError(CatalogError):
    # Bulunamayan oyun kimliğini hata mesajına ekler
    def __init__(self, game_id: str) -> None:
        self.game_id = game_id
        super().__init__(f"Oyun bulunamadı: '{game_id}'")


# Aynı kimliğe sahip oyunun tekrar eklenmeye çalışılması hatası
class DuplicateGameError(CatalogError):
    # Çakışan oyun kimliğini hata mesajına ekler
    def __init__(self, game_id: str) -> None:
        self.game_id = game_id
        super().__init__(f"Bu kimliğe sahip oyun zaten mevcut: '{game_id}'")


# İzin verilmeyen yayın durumu geçişi hatası
class InvalidGameStateError(CatalogError):
    # Mevcut durum ve hedeflenen geçersiz durumu bildirir
    def __init__(self, current_status: str, target_status: str) -> None:
        self.current_status = current_status
        self.target_status = target_status
        super().__init__(
            f"Geçersiz durum geçişi: '{current_status}' -> '{target_status}'"
        )


# Yayında olmayan bir oyunun oynatılmaya çalışılması hatası
class GameNotPlayableError(CatalogError):
    # Oynanamayan oyunun kimliğini ve mevcut durumunu bildirir
    def __init__(self, game_id: str, status: str) -> None:
        self.game_id = game_id
        self.status = status
        super().__init__(
            f"Oyun şu an oynanabilir durumda değil ('{game_id}', durum: '{status}')"
        )


# Geçersiz abonelik seviyesi veya sistem gereksinimi hatası
class InvalidTierError(CatalogError):
    # Geçersiz paket adını ve izin verilen paketleri bildirir
    def __init__(self, tier: str, allowed_tiers: tuple[str, ...]) -> None:
        self.tier = tier
        self.allowed_tiers = allowed_tiers
        allowed_text = ", ".join(allowed_tiers)
        super().__init__(
            f"Geçersiz abonelik seviyesi: '{tier}'. Geçerli seviyeler: {allowed_text}"
        )


# Katalog deposu dosya okuma ve yazma hatası
class CatalogStorageError(CatalogError):
    # Depolama işlemini ve sistem hata detayını bildirir
    def __init__(self, operation: str, detail: str) -> None:
        self.operation = operation
        self.detail = detail
        super().__init__(f"Katalog depolama hatası ({operation}): {detail}")