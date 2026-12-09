# Modül 4 Başarım ve Sosyal

KaroAs, ekip 18 · Kişi 4 · `main.py` adım 4

Modül, oyuncu ve oyun bazında başarımları, arkadaşlıkları ve açılan başarımlardan kazanılan puanları yönetir. Python 3.10 ve üzerini destekler. Standart kütüphane yeterlidir.

| Dosya | Başlıca içerik |
| --- | --- |
| `base.py` | `AchievementBase`, `AchievementStatus`, durum geçişleri, `from_dict`, `get_point_tiers` |
| `implementations.py` | `StoryAchievement`, `SkillAchievement`, `SocialAchievement`, `AchievementService` |
| `repository.py` | `AchievementRepository`, başarım kayıtları ve çift yönlü arkadaşlıklar |
| `exceptions.py` | `AchievementError`, `FriendshipError` ve özel hataları |
| `demo.py` | İki oturumun ardından ilerleme, puan, geri alma ve liderlik tablosu örneği |
| `tests/test_module_4.py` | Alt sınıflar, kayıt işlemleri, servis, arkadaşlık, liderlik ve oturum bitişi testleri |
| `scripts/modul_kontrol.py` | Modülün net satır sayısı ve testleri |

## Çalıştırma

```bash
python -m app.modules.module_4.demo
python -m unittest discover -s tests -p test_module_4.py -v
python scripts/modul_kontrol.py 4
```

## Oturum bağlantısı

`AchievementService.update_progress_from_session(player_id, game_id, duration_minutes)` oyuncunun o oyundaki toplam süresini günceller ve yeni açılan başarım nesnelerini döndürür. Yalnızca oyuncu ve oyunla eşleşen `IN_PROGRESS` kayıtları değerlendirilir. Sosyal başarımın arkadaş sayısı depodan okunur. Oturumdan alınabiliyorsa bölüm, skor ve ortak oturum bilgisi `context` ile aktarılır. `session_id` verildiğinde aynı oyuncu, oyun ve oturum kaydı tekrar sayılmaz.

## Çok biçimlilik ve kayıt

- Toplam puan hesabında servis her açık başarım için `calculate_awarded_points()` çağırır. Beceri başarımı kendi zorluk çarpanını uygular.
- Oturum bitişinde servis her adayda `check_unlock_condition(context)` çağırır. Hikâye başarımı bölüme, beceri başarımı skora, sosyal başarım arkadaş ve ortak oturum sayılarına bakar.
- `to_dict()` başarım alanlarını sözlüğe çevirir. Örneğin `StoryAchievement.from_dict(kayit)` alanları doğrular ve kayıtlı durumu geri yükler. Arkadaşlıklar, başarımlar ve oturum sayaçları uygulama çalışırken bellekte tutulur.
- `get_point_tiers()` Bronz için 1, Gümüş için 50 ve Altın için 100 puan eşiğini verir. Liderlik sırası oyuncuların toplam puanından hesaplanır.
