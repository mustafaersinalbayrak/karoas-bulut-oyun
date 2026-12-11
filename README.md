# karoas-bulut-oyun
# Karoas Bulut Oyun Platformu

* **Ekip No:** 18
* **Ekip Adı:** Karoas
* **GitHub Deposu:** https://github.com/mustafaersinalbayrak/karoas-bulut-oyun
* **Proje Konusu:** Nesne Yönelimli Programlama (NYP) ilkeleri (Soyutlama, Kapsülleme, Kalıtım, Çok Biçimlilik) kullanılarak geliştirilmiş modüler Bulut Oyun Platformu yönetim sistemi.

---

## Ekip Üyeleri ve Sorumlu Oldukları Modüller

1. **Ömer Taha Savaş** (`WarMajor`) — **Modül 1:** Oyun Kataloğu ve Lisans/Erişim Yönetimi
2. **Recep İrfan Ergin** (`recepirfanergin`) — **Modül 2:** Oyun Oturumu ve Sunucu Kaynak Yönetimi
3. **Mustafa Ersin Albayrak** (`mustafaersinalbayrak`) — **Modül 3:** Abonelik ve Paket Yönetimi
4. **Muhammed Emin Bayraktar** (`k7llu`) — **Modül 4:** Sosyal Etkileşim ve Başarım Sistemi

---

## Bağımlılıklar

* **Python 3.10+**
* Harici bir üçüncü parti kütüphane (`pip` paketi) gerektirmez. Tamamen Python standart kütüphaneleri (`abc`, `enum`, `json`, `uuid`, `datetime`, `pathlib`, `tempfile`, `unittest`) ile geliştirilmiştir.

---

## Çalıştırma Komutları

Tüm komutlar proje kök dizininde (`main.py` dosyasının bulunduğu klasörde) çalıştırılmalıdır.

### 1. Ana Uygulama (Modüller Arası Entegrasyon Senaryosu)
```bash
python main.py
```

### 2. Modül Demoları
```bash
python -m app.modules.module_1.demo
python -m app.modules.module_2.demo
python -m app.modules.module_3.demo
python -m app.modules.module_4.demo
```

### 3. Birim Testleri
```bash
python -m unittest discover -s tests -v
```
*(Modül 2 ve Modül 3 test dosyalarını doğrudan çalıştırmak için:)*
```bash
python tests/test_module_2.py
python tests/test_module_3.py
```

---

## Proje Mimarisi, Dosyalar ve Sınıflar

### Kök Dizin
* `main.py`: Dört modülün birlikte çalıştığı uçtan uca entegrasyon senaryosu.

### Modül 1 — Oyun Kataloğu Yönetimi (`app/modules/module_1/`) | Ömer Taha Savaş
* `base.py`: `GameStatus` (Enum), `GameBase` (ABC — soyut temel sınıf)
* `implementations.py`: `SinglePlayerGame`, `MultiplayerGame`, `VirtualRealityGame` (alt sınıflar), `CatalogService` (iş kuralları ve çok biçimli kaynak hesabı)
* `repository.py`: `CatalogRepository` (bellek içi veri yönetimi, filtreleme ve JSON kalıcılık)
* `exceptions.py`: `CatalogError`, `InvalidGameDataError`, `InvalidTierError`, `InvalidGameStateError`, `DuplicateGameError`, `GameNotFoundError`, `GameNotPlayableError`, `CatalogStorageError`
* `demo.py`: `run_demo()` (Modül 1 uçtan uca gösterim senaryosu)
* `__init__.py`: Modül dış arayüzü (`__all__`)
* `tests/test_module_1.py`: `TestGameBaseAndEncapsulation`, `TestGameSubclassesAndPolymorphism`, `TestCatalogRepository`, `TestCatalogService` (15 birim testi)

### Modül 2 — Oturum Yönetimi (`app/modules/module_2/`) | Recep İrfan Ergin
* `base.py`: Oturum durumları ve soyut temel oturum sınıfı
* `implementations.py`: `StandardSession`, `HighQualitySession`, `LowLatencySession` alt sınıfları ve oturum servis sınıfı
* `repository.py`: Oturum kayıtları depolama, filtreleme ve JSON yedekleme sınıfı
* `exceptions.py`: Oturum doğrulama, durum geçişi ve eş zamanlı oturum özel istisna sınıfları
* `demo.py` & `__init__.py`: Modül 2 demo akışı ve paket tanımları
* `tests/test_module_2.py`: Modül 2 birim testleri

### Modül 3 — Abonelik ve Paket Yönetimi (`app/modules/module_3/`) | Mustafa Ersin Albayrak
* `base.py`: Abonelik durumları ve soyut temel abonelik sınıfı
* `implementations.py`: Abonelik paketi alt sınıfları (`Basic`, `Premium`, `Family`), promosyon, bakiye ve yenileme servis sınıfı
* `repository.py`: Abonelik depolama, sayfalama, denetim günlüğü (*audit log*) ve dışa aktarma sınıfı
* `exceptions.py`: Abonelik doğrulama, bakiye ve durum geçişi özel istisna sınıfları
* `demo.py` & `__init__.py`: Modül 3 demo akışı ve paket tanımları
* `tests/test_module_3.py`: Modül 3 birim testleri

### Modül 4 — Sosyal ve Başarım Sistemi (`app/modules/module_4/`) | Muhammed Emin Bayraktar
* `base.py`: Başarım durumları ve soyut temel başarım sınıfı
* `implementations.py`: Hikâye, beceri ve sosyal başarım alt sınıfları, arkadaşlık ve liderlik tablosu servis sınıfı
* `repository.py`: Başarım ve oyuncu ilerleme depolama sınıfı
* `exceptions.py`: Başarım ve sosyal etkileşim özel istisna sınıfları
* `demo.py` & `__init__.py`: Modül 4 demo akışı ve paket tanımları
* `tests/test_module_4.py`: `BasarimTemelSinifTestleri`, `BasarimTurleriTestleri` (19 birim testi)