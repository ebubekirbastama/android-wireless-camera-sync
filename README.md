# EBS Camera Sync

**EBS Camera Sync**, Android telefonun kamera klasörünü Wi‑Fi ADB üzerinden takip eden ve yeni çekilen fotoğraf/video dosyalarını bilgisayara otomatik aktaran masaüstü Python uygulamasıdır.

Uygulama; USB ile Wi‑Fi ADB açma, Android 11+ kablosuz eşleştirme, manuel IP:PORT bağlantısı, canlı dosya takibi, otomatik yeniden bağlanma ve fotoğraf önizleme özellikleri içerir.

---

## Özellikler

- Android `DCIM/Camera` klasörünü canlı takip eder.
- Yeni çekilen fotoğraf ve videoları otomatik indirir.
- Dosyaları masaüstünde `ebsresimler` klasörüne kaydeder.
- JPG, JPEG, PNG, MP4, HEIC ve WEBP dosyalarını destekler.
- JPG, JPEG, PNG ve WEBP dosyaları için anlık önizleme gösterir.
- USB üzerinden `adb tcpip 5555` ile Wi‑Fi ADB başlatabilir.
- Android 11 ve üzeri cihazlarda `adb pair` ile kablosuz eşleştirme yapabilir.
- Manuel `IP:PORT` bağlantısını destekler.
- Wi‑Fi kopmalarında ADB sunucusunu yeniden başlatıp bağlantıyı kurtarmaya çalışır.
- Koyu tema, canlı log ekranı ve transfer durumu gösterimi vardır.

---

## Gereksinimler

### Bilgisayar

- Windows işletim sistemi önerilir.
- Python 3.9 veya üzeri
- ADB kurulumu
- Python paketleri:
  - Pillow

### Telefon

- Android telefon
- Geliştirici seçenekleri açık olmalı
- USB hata ayıklama açık olmalı
- Kablosuz hata ayıklama kullanılacaksa Android 11+ önerilir
- Telefon ve bilgisayar aynı Wi‑Fi ağında olmalı

---

## ADB Kurulumu

Uygulama varsayılan olarak ADB dosyasını şu konumda arar:

```text
C:\adb\adb.exe
```

ADB farklı bir konumdaysa sistem PATH içine eklenmiş olması gerekir. Program önce `C:\adb\adb.exe` dosyasını kontrol eder, bulamazsa PATH üzerinden `adb` komutunu arar.

ADB kontrolü için Komut İstemi veya PowerShell'de şunu çalıştırabilirsiniz:

```powershell
adb version
```

---

## Python Paket Kurulumu

```powershell
pip install pillow
```

Tkinter genellikle Python ile birlikte gelir. Eksikse Python kurulumunu yeniden düzenleyip Tkinter bileşenini ekleyin.

---

## Çalıştırma

Dosya adınız örneğin `ebs_kamera_sync.py` ise:

```powershell
python ebs_kamera_sync.py
```

Program açıldığında koyu temalı arayüz gelir ve ADB kontrolü otomatik yapılır.

---

## Kullanım

### 1. USB ile Wi‑Fi ADB Açma

1. Telefonu USB kabloyla bilgisayara bağlayın.
2. Telefonda USB hata ayıklama iznini onaylayın.
3. Programda **USB İLE WI-FI ADB AÇ (tcpip 5555)** butonuna basın.
4. Program telefonun Wi‑Fi IP adresini bulur.
5. ADB TCP/IP portunu `5555` olarak açar.
6. Kablosuz bağlantı kurulduktan sonra canlı takip başlar.

Bu yöntemden sonra USB kabloyu çıkarabilirsiniz.

---

### 2. Android 11+ Kablosuz Eşleştirme

1. Telefonda şu menüye girin:

```text
Geliştirici seçenekleri > Kablosuz hata ayıklama > Cihazı eşleştir
```

2. Programda **ANDROID 11+ EŞLEŞTİR (adb pair)** butonuna basın.
3. Telefonda görünen eşleştirme IP:PORT bilgisini girin.
4. Eşleştirme kodunu girin.
5. Normal bağlantı IP:PORT bilgisini girin.
6. **Eşleştir ve Bağlan** butonuna basın.

Başarılı olursa canlı takip otomatik başlar.

---

### 3. Manuel Kablosuz Bağlantı

Daha önce Wi‑Fi ADB açıldıysa veya telefon bağlantı portu biliniyorsa:

1. **MANUEL KABLOSUZ BAĞLAN (IP:PORT)** butonuna basın.
2. Örnek formatta adres girin:

```text
192.168.1.55:5555
```

3. **Bağlan** butonuna basın.

---

## Dosyalar Nereye Kaydedilir?

Aktarılan dosyalar masaüstünde şu klasöre kaydedilir:

```text
Desktop\ebsresimler
```

Masaüstü klasörü bulunamazsa kullanıcının ana klasörü altında `ebsresimler` klasörü oluşturulur.

Aynı isimde dosya varsa program dosyanın üzerine yazmaz. Yeni dosyaya `_1`, `_2` gibi ek numaralar verir.

---

## Desteklenen Dosya Türleri

Aktarım için desteklenen dosyalar:

```text
.jpg, .jpeg, .png, .mp4, .heic, .webp
```

Önizleme için desteklenen dosyalar:

```text
.jpg, .jpeg, .png, .webp
```

MP4 ve HEIC dosyaları indirilir; ancak uygulama içinde önizleme gösterilmez.

---

## Sorun Giderme

### ADB bulunamadı hatası

Şunları kontrol edin:

- `C:\adb\adb.exe` gerçekten var mı?
- ADB PATH ortam değişkenine eklendi mi?
- `adb version` komutu çalışıyor mu?

---

### USB cihaz bulunamadı

- Telefon USB kabloyla bağlı mı?
- USB hata ayıklama açık mı?
- Telefonda RSA izin penceresi çıktıysa onaylandı mı?
- Şu komutla cihaz görünüyor mu?

```powershell
adb devices
```

Cihaz `unauthorized` görünüyorsa telefon ekranından izni onaylayın.

---

### Telefon IP adresi alınamadı

- Telefon Wi‑Fi ağına bağlı mı?
- Telefon ve bilgisayar aynı ağda mı?
- VPN, misafir ağ veya istemci izolasyonu bağlantıyı engelliyor olabilir.

---

### Kablosuz bağlantı kurulamıyor

Şunları deneyin:

```powershell
adb kill-server
adb start-server
adb connect TELEFON_IP:5555
```

Örnek:

```powershell
adb connect 192.168.1.55:5555
```

Android 11+ kablosuz hata ayıklamada bağlantı portu `5555` olmayabilir. Telefonda görünen bağlantı IP:PORT değeri kullanılmalıdır.

---

### Dosya aktarımı başlamıyor

- Program açıldığında mevcut dosyaları “bilinen dosya” kabul eder.
- Sadece program çalıştıktan sonra oluşan yeni kamera dosyalarını indirir.
- Test için program bağlıyken yeni bir fotoğraf çekin.

---

### Wi‑Fi koparsa ne olur?

Program belirli aralıklarla kamera klasörünü kontrol eder. Birkaç deneme boyunca dosya listesi alınamazsa ADB sunucusunu yeniden başlatıp aynı IP:PORT adresine tekrar bağlanmayı dener.

Bağlantı kurtarılamazsa manuel bağlantı butonuyla yeniden bağlanabilirsiniz.

---

## Teknik Bilgiler

Varsayılan ayarlar:

```python
ADB_PATH = r"C:\adb"
LOCAL_FOLDER_NAME = "ebsresimler"
REMOTE_CAMERA_PATH = "/storage/emulated/0/DCIM/Camera"
CHECK_INTERVAL = 1.5
RECENT_FILE_LIMIT = 25
```

Program, telefondaki en güncel kamera dosyalarını şu komut mantığıyla listeler:

```bash
adb shell ls -1t /storage/emulated/0/DCIM/Camera
```

Yeni dosya tespit edildiğinde şu mantıkla bilgisayara çeker:

```bash
adb pull /storage/emulated/0/DCIM/Camera/DOSYA_ADI Desktop/ebsresimler/DOSYA_ADI
```

---

## Güvenlik Notu

Kablosuz ADB açıkken telefon aynı ağdaki cihazlardan erişilebilir hale gelebilir. İşiniz bittikten sonra kablosuz hata ayıklamayı kapatmanız veya ADB bağlantısını kesmeniz önerilir.

Bağlantıyı kesmek için:

```powershell
adb disconnect
```

Telefon tarafında da **Kablosuz hata ayıklama** seçeneğini kapatabilirsiniz.

---

## Proje Dosyası

Ana uygulama dosyası:

```text
ebs_kamera_sync.py
```

Uygulama doğrudan çalıştırılabilir bir Tkinter arayüzü içerir.

---

## Kısa Özet

EBS Camera Sync, Android telefonda çekilen yeni fotoğraf ve videoları Wi‑Fi ADB üzerinden bilgisayara otomatik aktarmak için hazırlanmış pratik bir masaüstü aracıdır. Özellikle haber, saha çekimi, sosyal medya ve hızlı görsel aktarım işlerinde kullanılabilir.
