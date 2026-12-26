# SnowyTaskbar

Windows görev çubuğu üzerinde çalışan, kar yağışı, kar birikimi, etkileşimli kardan adamlar ve yılbaşı ağacı animasyonları sunan **Python + PySide6** masaüstü uygulaması.

![SnowyTaskbar görev çubuğu görünümü](assets/snowtask.png)

## Özellikler

- Görev çubuğu üzerinde dinamik kar yağışı ve biriken kar katmanı
- Farklı renklere sahip kardan adam figürleri ve yılbaşı temalı sahne öğeleri
- Windows kurulum paketi (`SnowyTaskbar_Setup.exe`) ile dağıtım desteği

## Kurulum

### Hazır Kurulum Dosyası (Önerilen)

1. [SnowyTaskbar v1.0.0 Release](https://github.com/llbberat/SnowyTaskbar/releases/tag/v1.0.0) sayfasından `SnowyTaskbar_Setup.exe` dosyasını indir.
2. Kurulum sihirbazını çalıştır.

### Kaynak Koddan Çalıştırma

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python kardan.py