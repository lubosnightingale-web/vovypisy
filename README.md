# Výpisy firiem — ORSR + Finstat

Webová aplikácia na automatické sťahovanie PDF výpisov firiem z ORSR.sk a Finstat.sk.

---

## Nasadenie na Railway.app (zadarmo, 10 minút)

### 1. Vytvor účet
Choď na https://railway.app a zaregistruj sa (stačí GitHub účet).

### 2. Nahraj kód na GitHub
1. Vytvor nový repozitár na https://github.com/new
2. Nahraj všetky súbory z tohto priečinka:
   - `app.py`
   - `requirements.txt`
   - `Dockerfile`
   - `templates/index.html`

```bash
git init
git add .
git commit -m "init"
git remote add origin https://github.com/TVOJE_MENO/vypisy-firiem.git
git push -u origin main
```

### 3. Deploy na Railway
1. Na Railway klikni **"New Project"**
2. Vyber **"Deploy from GitHub repo"**
3. Vyber tvoj repozitár
4. Railway automaticky detekuje `Dockerfile` a nasadí aplikáciu
5. Po deployi klikni na projekt → **Settings → Networking → Generate Domain**
6. Dostaneš URL (napr. `vypisy-firiem.up.railway.app`) — zdieľaj ju s kolegami

### 4. Hotovo
Otvor URL v prehliadači a aplikácia je pripravená.

---

## Lokálne spustenie (s Pythonom)

```bash
pip install -r requirements.txt
playwright install chromium
python app.py
```

Otvor http://localhost:5000

---

## Použitie

1. Vyber zdroje (ORSR / Finstat)
2. Zadaj názov firmy a IČO
3. Klikni **Stiahnuť výpisy (ZIP)**
4. ZIP s PDF súbormi sa automaticky stiahne
