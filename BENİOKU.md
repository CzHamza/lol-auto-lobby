# LoL Otomatik Kabul / Ban / Pick Uygulaması - Kullanım Kılavuzu

Bu program şunları senin yerine otomatik yapar:
- Maç bulunduğunda **KABUL ET** butonuna otomatik basar
- Ban sırası geldiğinde senin belirlediğin şampiyonu otomatik banlar
- Pick sırası geldiğinde senin belirlediğin şampiyonu otomatik seçip kilitler

Hiçbir yere tıklamana gerek yok, arka planda kendi kendine çalışır. Sadece bir kere kurup açık bırakman yeterli.

---

## 1. Adım: Python'u Bilgisayarına Kur

Program Python denen bir dille yazıldı, o yüzden önce bilgisayarına Python kurman lazım (tek seferlik, 2 dakika sürer).

1. Şu adrese git: **https://www.python.org/downloads/**
2. Sarı/mavi **"Download Python"** butonuna tıkla, indir.
3. İndirdiğin dosyayı çalıştır (çift tıkla).
4. **ÇOK ÖNEMLİ:** Kurulum ekranının en altında **"Add python.exe to PATH"** diye bir kutucuk var. **Mutlaka işaretle (tik at).** Bunu atlarsan program çalışmaz.
5. **"Install Now"** butonuna bas, kurulumun bitmesini bekle.
6. Kurulum bitince **"Close"** de.
7. **ÖNEMLİ:** Kurulumdan sonra bilgisayarını **yeniden başlat**. Bunu atlarsan `run.bat` dosyasına çift tıkladığında hiçbir şey açılmayabilir (arka planda "Python bulunamadı" hatası olur ama görmezsin). Yeniden başlatmak bu sorunu çözer.

---

## 2. Adım: Programı İndir ve Aç

1. Sana gönderilen **lol-auto-lobby.zip** dosyasını indir.
2. Dosyaya sağ tıkla, **"Tümünü Ayıkla" / "Extract All"** de. (ZIP dosyasının içindekileri masaüstüne veya istediğin bir klasöre çıkar.)
3. Çıkan **lol-auto-lobby** klasörünü aç.

---

## 3. Adım: Gerekli Parçaları Yükle (Tek Seferlik)

1. **lol-auto-lobby** klasörünün içine gir.
2. Klasörün içinde boş bir yere **Shift tuşuna basılı tutarak sağ tıkla**.
3. Açılan menüden **"PowerShell penceresini burada aç"** veya **"Open PowerShell window here"** seçeneğine tıkla. (Bazı bilgisayarlarda "Komut penceresini burada aç" / "Open Command window here" yazabilir, o da olur.)
4. Açılan siyah/mavi pencereye şunu yaz ve Enter'a bas:

   ```
   pip install -r requirements.txt
   ```

5. Bir sürü yazı akacak, bitmesini bekle (yaklaşık 10-20 saniye sürer). Hata almazsan tamamdır, bu adımı bir daha yapmana gerek yok.

**Not:** Eğer "pip is not recognized" gibi bir hata alırsan, 1. Adım'daki **"Add python.exe to PATH"** kutucuğunu işaretlemeyi unutmuş olabilirsin. Python'u kaldırıp (Denetim Masası > Program Kaldır) yeniden kur, bu sefer kutucuğu işaretle.

---

## 4. Adım: Hangi Şampiyonları Ban/Pick Edeceğini Ayarla

1. **lol-auto-lobby** klasörünün içindeki **run.bat** dosyasına **çift tıkla**. Program görev çubuğunun sağ altında (saat'in yanında, gizli ikonlar arasında olabilir) küçük yeşil bir ikon olarak belirir.
2. O ikona **sağ tıkla**.
3. Açılan menüden **"Edit champions..."** seçeneğine tıkla.
4. Açılan pencerede iki kutu göreceksin:
   - **Üstteki kutu (Ban priority):** Hangi şampiyonu banlamak istediğini yaz. Her satıra bir şampiyon adı. En üstteki en öncelikli olur — yani üstteki şampiyon banlıysa veya alınmışsa, bir alttakine geçer.
   - **Alttaki kutu (Pick priority):** Hangi şampiyonu oynamak istediğini aynı şekilde yaz.

   Örnek:
   ```
   Katarina
   Yasuo
   Zed
   ```

   Bu örnekte program önce Katarina'yı banlamaya çalışır, o banlıysa Yasuo'ya, o da alınmışsa Zed'e geçer.

   **Pick listesine sadece SAHİP OLDUĞUN şampiyonları yaz.** Program şampiyonu satın alıp almadığını kontrol etmiyor, sahip olmadığın bir şampiyonu yazarsan oyun kilitlemeyi reddeder.

5. Yazım hatası yaparsan (örneğin "Katrina" yazarsan) program sana "bunu mu demek istedin?" diye önerir, kaydetmeden önce uyarır.
6. **"Save"** butonuna bas.

---

## 5. Adım: Kullan

1. **run.bat** dosyasına çift tıklayarak programı başlat (her bilgisayarı açtığında bunu tekrar yapman gerekir — otomatik başlamaz).
2. League of Legends'ı aç, sıraya gir.
3. Maç bulunduğunda program otomatik kabul eder.
4. Ban/pick sırası geldiğinde otomatik banlar/seçer.
5. Programı kapatmak istersen sağ alttaki ikona sağ tıkla, **"Quit"** de.

---

## Görev Çubuğu Menüsü Ne İşe Yarar?

İkona sağ tıklayınca gördüğün seçenekler:

| Seçenek | Ne yapar |
|---|---|
| **Status: ...** | Şu an ne yaptığını gösterir (bağlandı, kabul etti, banladı vs.) |
| **Auto Accept** | Otomatik kabul etmeyi açar/kapatır |
| **Auto Ban** | Otomatik ban etmeyi açar/kapatır |
| **Auto Pick** | Otomatik pick etmeyi açar/kapatır |
| **Edit champions...** | Ban/pick listelerini değiştirir (4. Adım) |
| **Reload champion list** | Şampiyon listesini yeniden yükler |
| **Open log file** | Bir sorun olursa teknik kayıt dosyasını açar |
| **Quit** | Programı kapatır |

Bir özelliği geçici olarak kapatmak istersen (örneğin sadece kabul etsin, ban etmesin), ilgili seçeneğe tıklaman yeterli, tekrar tıklayınca geri açılır.

---

## Sorun Yaşarsan

- **"Client bulunamadı" / hiçbir şey olmuyor:** League of Legends istemcisinin (client) açık olduğundan emin ol.
- **run.bat'a çift tıklıyorum, hiçbir şey açılmıyor (ikon çıkmıyor):** Büyük ihtimalle Python'u kurduktan sonra bilgisayarını yeniden başlatmadın. Bilgisayarı yeniden başlat ve tekrar dene. (Yeni sürümde bu durumda artık ekranda kırmızı bir uyarı penceresi de açılıp sana ne yapman gerektiğini söyler.)
- **Ban/pick çalışmıyor:** İkona sağ tıkla, en üstteki **"Status"** yazısına bak, orada neden çalışmadığı yazar (örneğin "şampiyon adı tanınmadı" gibi).
- **Daha detaylı bilgi lazım:** İkona sağ tıkla, **"Open log file"** de, açılan `worker.log` dosyasının içeriğini kopyalayıp bana gönder, sorunu bulayım.

---

## Önemli Uyarı

Bu tür programlar (oyun istemcisini otomatik yöneten programlar) Riot Games'in kullanım şartlarına teknik olarak aykırıdır. Yani hesap açısından (çok düşük de olsa) teorik bir risk var. Kullanıp kullanmama kararı sana ait — sadece bilgin olsun istedik.