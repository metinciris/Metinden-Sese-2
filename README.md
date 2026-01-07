# Metinden-Sese-2
GitHub Pages arayüz + localhost servis web sayfasından local yapay zeka ses üretimi

# GitHub Pages Arayüz + Localhost Piper TTS

Bu repo iki parçadan oluşur:

1) **GitHub Pages**: `index.html` (statik arayüz)  
2) **Localhost servis**: `local_server/server.py` (Piper ile TTS üretir)

## Kullanım

### 1) Local server'ı başlat
`local_server/run.bat` çift tıkla.

İlk çalıştırmada Türkçe model otomatik iner: `tr_TR-dfki-medium`

### 2) Arayüzü aç
GitHub Pages linkini aç (veya yerelde `index.html`).

Sayfadaki `Local API` alanı varsayılan:
`http://127.0.0.1:5005`

### 3) Metni yapıştır, Üret + Çal / Üret + İndir

## Not
- GitHub Pages, Python çalıştırmadığı için ses üretimi her zaman localhost servisten yapılır.
- CORS açıktır (sayfa localhost'a istek atabilsin).

