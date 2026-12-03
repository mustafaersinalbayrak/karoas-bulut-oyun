# Oturum modülündeki tüm özel hatalar için temel istisna sınıfı.
class SessionModuleError(Exception):
    # Hata mesajı ve isteğe bağlı hata kodu ile istisnayı başlatır.
    def __init__(self, message: str, error_code: str = "SESSION_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code

    # Hatanın okunabilir sözlük temsilini döndürür.
    def to_dict(self) -> dict[str, str]:
        return {"error_code": self.error_code, "message": self.message}


# Geçersiz parametre veya alan doğrulama hatasında fırlatılır.
class SessionValidationError(SessionModuleError):
    # Hatalı alan adı ve mesaj bilgisiyle doğrulama hatasını oluşturur.
    def __init__(self, field_name: str, message: str) -> None:
        self.field_name = field_name
        full_message = f"Geçersiz '{field_name}' değeri: {message}"
        super().__init__(full_message, error_code="SESSION_VALIDATION_ERROR")


# İzin verilmeyen bir oturum durum geçişi denendiğinde fırlatılır.
class InvalidSessionStateError(SessionModuleError):
    # Mevcut durum ve hedef durum bilgisiyle durum geçiş hatasını oluşturur.
    def __init__(self, current_status: str, target_status: str) -> None:
        self.current_status = current_status
        self.target_status = target_status
        message = f"Oturum '{current_status}' durumundan '{target_status}' durumuna geçirilemez."
        super().__init__(message, error_code="INVALID_SESSION_STATE")


# İstenen ID ile eşleşen oturum bulunamadığında fırlatılır.
class SessionNotFoundError(SessionModuleError):
    # Bulunamayan oturum kimliğiyle hata nesnesini oluşturur.
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        message = f"'{session_id}' kimlikli oturum bulunamadı."
        super().__init__(message, error_code="SESSION_NOT_FOUND")


# Aynı ID ile zaten kayıtlı bir oturum tekrar eklenmek istendiğinde fırlatılır.
class DuplicateSessionError(SessionModuleError):
    # Çakışan oturum kimliğiyle hata nesnesini oluşturur.
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        message = f"'{session_id}' kimlikli oturum zaten mevcut."
        super().__init__(message, error_code="DUPLICATE_SESSION")


# Oyuncunun eş zamanlı aktif oturum limiti aşıldığında fırlatılır.
class ConcurrentSessionError(SessionModuleError):
    # Oyuncu kimliği ve aktif oturum sayısıyla hata nesnesini oluşturur.
    def __init__(self, player_id: str, active_count: int) -> None:
        self.player_id = player_id
        self.active_count = active_count
        message = f"'{player_id}' oyuncusunun zaten {active_count} aktif oturumu var."
        super().__init__(message, error_code="CONCURRENT_SESSION_LIMIT")


# Katalog servisinde yayında olmayan bir oyun için oturum açılmak istendiğinde fırlatılır.
class GameNotPlayableError(SessionModuleError):
    # Oynanamayan oyun kimliğiyle hata nesnesini oluşturur.
    def __init__(self, game_id: str) -> None:
        self.game_id = game_id
        message = f"'{game_id}' kimlikli oyun şu anda yayında değil veya oynanamaz."
        super().__init__(message, error_code="GAME_NOT_PLAYABLE")


# Abonelik servisinde aktif abonelik veya yeterli süre olmadığında fırlatılır.
class InsufficientSubscriptionError(SessionModuleError):
    # Oyuncu kimliği ve eksik durum mesajıyla hata nesnesini oluşturur.
    def __init__(self, player_id: str, reason: str = "Aktif abonelik veya yeterli süre yok.") -> None:
        self.player_id = player_id
        message = f"'{player_id}' oyuncusu için oturum başlatılamadı: {reason}"
        super().__init__(message, error_code="INSUFFICIENT_SUBSCRIPTION")


# JSON okuma veya yazma sırasında dosya sistemi hatası oluştuğunda fırlatılır.
class SessionStorageError(SessionModuleError):
    # Dosya yolu ve hata detayıyla depolama hatasını oluşturur.
    def __init__(self, file_path: str, detail: str) -> None:
        self.file_path = file_path
        message = f"'{file_path}' depolama işlemi başarısız: {detail}"
        super().__init__(message, error_code="SESSION_STORAGE_ERROR")
