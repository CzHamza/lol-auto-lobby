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

---

## 2. Adım: Programı İndir ve Aç

1. Sana gönderilen **lol-auto-lobby.zip** dosyasını indir.
2. Dosyaya sağ tıkla, **"Tümünü Ayıkla" / "Extract All"** de. (ZIP dosyasının içindekileri masaüstüne veya istediğin bir klasöre çıkar.)
3. Çıkan **lol-auto-lobby** klasörünü aç.

---

## 3. Adım: Gerekli Parçaları Yükle (Tek Seferlik)

1. **lol-auto-lobby** klasörünün içine gir.
2. Klasörün içinde boş bir yere **Shift tuşuna basılı tutarak sağ tıkla**.
3. Açılan menüden **"PowerShell penceresini burada aç"** veya **"Open PowerShell window here"** seçeneğine tıkla. (Bazı bilgisayarlarda "Komut penceresini burada aç" / "Open Command window here" yazabilir, o da olur. **Not:** Eğer bilgisayarında WSL/Ubuntu gibi bir Linux ortamı da kuruluysa, o değil, normal Windows PowerShell/Komut İstemi açıldığından emin ol.)
4. Açılan siyah/mavi pencereye şunu yaz ve Enter'a bas:

   ```
   pip install -r requirements.txt
   ```

5. Bir sürü yazı akacak, bitmesini bekle (yaklaşık 10-20 saniye sürer). Hata almazsan tamamdır, bu adımı bir daha yapmana gerek yok.

**Not:** Eğer "pip is not recognized" gibi bir hata alırsan, 1. Adım'daki **"Add python.exe to PATH"** kutucuğunu işaretlemeyi unutmuş olabilirsin. Python'u kaldırıp (Denetim Masası > Program Kaldır) yeniden kur, bu sefer kutucuğu işaretle.

---

## 4. Adım: Programı Aç ve Ayarları Yap

1. **lol-auto-lobby** klasörünün içindeki **run.bat** dosyasına **çift tıkla**.
2. Program açılınca tarayıcın (Chrome/Edge vb.) otomatik olarak bir kontrol paneli açar. Açılmazsa tarayıcına şu adresi yaz: **http://127.0.0.1:7331**
3. Ayrıca görev çubuğunun sağ altında (saatin yanında, gizli ikonlar arasında olabilir) küçük bir ikon belirir — panele tekrar ulaşmak veya programı kapatmak için ona sağ tıklayabilirsin.

Kontrol panelinde şunları göreceksin:

- **Automation (Otomasyon):** Üç anahtar var — Auto accept (otomatik kabul), Auto ban (otomatik ban), Auto pick (otomatik seçim). İstemediğini kapatabilirsin.
- **Timing (Zamanlama):** Program, yakalanma riskini azaltmak için işlemleri anında değil, belirlediğin süre aralığında **rastgele bir anda** yapar. Örneğin "ban 2–6 saniye" dersen, ban sıran gelince 2 ile 6 saniye arasında rastgele bir anda banlar (insan gibi görünsün diye). Bu süreleri buradan ayarlarsın. (Program her zaman oyun süresi dolmadan işlemi yapacak şekilde kendini ayarlar, yani geç kalıp ban/pick'i kaçırmaz.)
- **Ban priority / Pick priority (Ban ve Seçim Önceliği):** "+ Add champion" butonuna bas, açılan pencerede şampiyon ara ve tıkla — listeye eklenir. En üstteki en yüksek öncelikli olur; o şampiyon banlıysa/alınmışsa program bir alttakine geçer. Şampiyonları sürükleyerek veya ok tuşlarıyla sıralayabilir, çarpı (×) ile silebilirsin.
- **Different lists per role (Role göre farklı listeler):** Bu anahtarı açarsan her mevki (Top/Jungle/Mid/Bot/Support) için ayrı ban/pick listesi tutabilirsin. Oyunda hangi mevki sana atanırsa program o mevkinin listesini kullanır; o mevkinin listesi boşsa (ya da mevki atanmadıysa) **Default** listesine döner. Oyunda atandığın mevki, sekmelerde canlı olarak işaretlenir.

**Not:** Pick (seçim) listesine sadece **sahip olduğun** şampiyonları ekle. Program sahiplik kontrolü yapmıyor; sahip olmadığın bir şampiyonu koyarsan oyun onu kilitlemeyi reddeder.

Yaptığın her değişiklik **otomatik kaydedilir** (ayrıca "Save" butonuna basmana gerek yok).

---

## 5. Adım: Kullan

1. **run.bat** dosyasına çift tıklayarak programı başlat (her bilgisayarı açtığında bunu tekrar yapman gerekir — otomatik başlamaz).
2. League of Legends'ı aç, sıraya gir.
3. Maç bulunduğunda program (belirlediğin gecikmeyle) otomatik kabul eder.
4. Ban/pick sırası geldiğinde otomatik banlar/seçer.
5. Kontrol panelinin altındaki **"Quit app"** butonuyla ya da görev çubuğu ikonuna sağ tıklayıp **"Quit"** diyerek programı kapatabilirsin.

Panelin sağ üstünde programın o an ne yaptığını (bağlandı mı, hangi aşamada, ne banladı vb.) canlı olarak görebilirsin.

---

## Görev Çubuğu İkonu

Ayarların çoğu artık tarayıcıdaki kontrol panelinde. Görev çubuğundaki ikona sağ tıklayınca sadece şunlar var:

| Seçenek | Ne yapar |
|---|---|
| **Open dashboard** | Kontrol panelini tarayıcıda tekrar açar |
| **Status: ...** | Programın o an ne yaptığını gösterir |
| **Quit** | Programı tamamen kapatır |

---

## Sorun Yaşarsan

- **"Client bulunamadı" / hiçbir şey olmuyor:** League of Legends istemcisinin (client) açık olduğundan emin ol.
- **run.bat'a çift tıklıyorum, hiçbir şey açılmıyor (ikon çıkmıyor):** 3. Adım'daki `pip install -r requirements.txt` komutunu **Windows** tarafında (PowerShell veya Komut İstemi) çalıştırdığından emin ol — WSL/Ubuntu gibi bir Linux ortamında çalıştırırsan Windows'taki Python bu paketleri göremez ve program açılmaz.
- **Ban/pick çalışmıyor:** Kontrol panelinin sağ üstündeki canlı duruma bak — orada neden çalışmadığı yazar (örneğin "şampiyon adı tanınmadı" gibi).
- **Daha detaylı bilgi lazım:** `%USERPROFILE%\.lol-auto-lobby\worker.log` dosyasını aç, içeriğini kopyalayıp bana gönder, sorunu bulayım.

---

## Önemli Uyarı

Bu tür programlar (oyun istemcisini otomatik yöneten programlar) Riot Games'in kullanım şartlarına teknik olarak aykırıdır. Yani hesap açısından (çok düşük de olsa) teorik bir risk var. Kullanıp kullanmama kararı sana ait — sadece bilgin olsun istedik.
