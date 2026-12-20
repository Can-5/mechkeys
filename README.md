# KeySound FX (mechkeys)

Laptop klavyesine basıldığında gerçekçi mekanik klavye sesi çöten, düşük gecikmeli,
kaynak tüketimi minimum olan masaüstü ses motoru. Linux (KDE Plasma / Wayland / X11)
ve Windows 10/11 hedeflenmiştir.

## Özellikler

- **30 switch profili** (istenen 19 profil dahil): Cherry MX Blue / Brown / Red /
  Black, Gateron Yellow, Razer Green / Yellow, Logitech Mechanical, ASUS Gaming,
  Custom Mechanical, MacBook, Typewriter, Soft Membrane, Retro Keyboard,
  Sci-Fi Keyboard, Silent Mechanical, Clicky Keyboard, Linear Keyboard,
  Tactile Keyboard — her biri farklı bir sentezlenmiş ses karakterine sahiptir.
- **Press + release sesleri:** tuş bırakıldığında da profilinle tutarlı bir
  key-up sesi oynatılır.
- **Tuş bazlı sesler:** WASD, Space, Enter, Backspace, Shift gibi tuşlar için
  ayrı WAV dosyası atanabilir (per-key override).
- **Özel ses paketleri:** bir klasördeki WAV dosyaları anahtar-adı (stem) ile
  eşleştirilir ve tuş atamalarında kullanılabilir.
- **Ultra düşük gecikme:** `sounddevice` üzerinden callback tabanlı karıştırıcı;
  sesler üst üste binir, kesilmez, clipping'e maruz kalmaz.
- **Rastgele varyasyon:** her basışta küçük pitch/amplitude jitter; iki tuş
  aynı ses çıkarmaz.
- **Modern arayüz:** dark mode, büyük Enable/Disable düğmesi, profil seçici,
  ses seviyesi sliderı, test butonları (her tuş sınıfı için press / release),
  basıldığında görsel flash geri bildirimi, sistem başlangıçında çalıştırma seçeneği.
- **Global klavye yakalama:** Linux'ta `evdev` (Wayland/X11), X11 fallback'te
  `pynput`. Klavyeyi bozmaz, engellemez veya değiştirmez; root yetkisi gerekmez.
- **Güvenlik:** config doğrulama, izin sıkılaştırma (700/600), oynatma hız
  sınırlayıcısı (DoS koruması), root uyarısı, tampon bütünlük kontrolü.
- Hiçbir telemetri, ağ erişimi, shell veya eval yok.

## Kurulum (Linux — Arch / CachyOS / Fedora KDE)

```bash
sudo pacman -S --needed python python-pip portaudio tk     # Arch/CachyOS
# sudo dnf install -y python3 python3-pip portaudio tk    # Fedora

cd mechkeys
python -m pip install --user -r requirements.txt
```

Tuş dinleme için `/dev/input/event*` okuma izni gerekir:

```bash
sudo usermod -aG input $USER
# oturumu kapatıp yeniden açın
```

## Çalıştırma

```bash
python -m mechkeys            # GUI ile
python -m mechkeys --no-gui   # arka planda (daemon)
python -m mechkeys --list-devices
python -m mechkeys --profile blue --volume 0.6
```

Ayarlar `~/.config/mechkeys/config.json` dosyasına kaydedilir.

## Paketleme

### Linux — AppImage

```bash
chmod +x build-appimage.sh
./build-appimage.sh
# üretir: KeySoundFX-0.2.0-x86_64.AppImage
```

Arch/CachyOS veya Fedora KDE sistem paketleri ve kurulum talimatları için
`docs/` ve `scripts/` klasörlerine bakın.

### Windows — .exe (PyInstaller)

Windows'ta PyInstaller ile tek-dosyalı `--windowed` (.exe) üretilir:

```bash
python -m pip install pyinstaller
pyinstaller --name mechkeys --onefile --windowed --noconfirm \
  --hidden-import numpy --hidden-import sounddevice \
  --hidden-import tkinter --hidden-import pynput \
  mechkeys/__main__.py
# üretir: dist/mechkeys.exe
```

GitHub Actions `windows-latest` job'ı bu derlemeyi otomatik yapar ve
`dist/windows/mechkeys.exe` artifact'ını yükler.

### macOS — .app + .dmg (PyInstaller)

macOS'ta PyInstaller `--onefile --windowed` bir `.app` bundle'ı üretir:

```bash
python -m pip install pyinstaller
pyinstaller --name mechkeys --onefile --windowed --noconfirm \
  --hidden-import numpy --hidden-import sounddevice \
  --hidden-import tkinter --hidden-import pynput \
  mechkeys/__main__.py
# üretir: dist/macos/mechkeys.app
hdiutil create -volname "KeySound FX" \
  -srcfolder dist/macos/mechkeys.app \
  -ov -format UDZO KeySoundFX-macos.dmg
```

GitHub Actions `macos-latest` job'ı `.app` ve `.dmg` artifact'larını yükler.

### Çok platformlu derleme (GitHub Actions)

`.github/workflows/build.yml` aşağıdaki matrisi çalıştırır:

| Job | Platform | Çıktı |
|-----|----------|-------|
| `ubuntu-latest` | Linux | `KeySoundFX-0.2.0-x86_64.AppImage` |
| `windows-latest` | Windows 10/11 | `dist/windows/mechkeys.exe` |
| `macos-latest` | macOS | `dist/macos/mechkeys.app` + `KeySoundFX-macos.dmg` |

Tag'lediğinizde (`v*`) veya el ile (`workflow_dispatch`) tetiklenir.
Artifact'lar 30 gün saklanır.

### Not: tuş bırakma (release) sesi

Windows ve macOS'ta `pynput` artık hem `on_press` hem de `on_release`
dinliyor, böylece tuş bırakıldığında profilinle tutarlı key-up sesi
çıkar. Linux'ta `evdev` zaten hem press hem release eventi verir.

## Profil listesi

`blue`, `brown`, `red`, `black`, `gateron_yellow`, `razer_green`, `razer_yellow`,
`logitech_mechanical`, `asus_gaming`, `custom_mechanical`, `macbook`,
`typewriter`, `soft_membrane`, `retro_keyboard`, `sci_fi_keyboard`,
`silent_mechanical`, `clicky_keyboard`, `linear_keyboard`, `tactile_keyboard`
(plus legacy: `topre`, `buckling`, `gateron_ink`, `kailh_box`, `silent`,
`zealio`, `holypanda`, `alps`, `romerg`, `optical`, `membrane`).

## Güvenlik & gizlilik

- Sıfır telemetri / ağ erişimi.
- Config dosyası 600, config dizini 700 izni ile saklanır.
- Root olarak çalıştırılmaması önerilir (uyarı verilir).
- Uygulama kapatıldığında tüm hook ve ses kaynakları temizlenir.

## Lisans

MIT
