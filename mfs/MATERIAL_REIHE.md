# MFS-Skript-Reihenfolge für Materialien und Querschnitte

## Wichtig: Vermeiden Sie Fehler beim Hinzufügen neuer Materialien

### Das Problem

Wenn Sie ein MFS-Skript haben, bei dem Stäbe auf `default` verweisen, und später versuchen, neue Materialien zu definieren, erhalten Sie diesen Fehler:

```
ValueError: No material named 'default' exists; 2 different materials are defined, so the default is ambiguous
```

### Die Lösung

Definieren Sie immer ein explizites `"default"`-Material ZUERSST in Ihrem MFS-Skript!

### Empfohlene Reihenfolge

```text
# Created with MyFEM GUI version 0.2.XXXX
model 2D xz x=right z=down

# 1. Material und Querschnitt ZUERST definieren
material default E=210E9 G=80770e9 nu=0.3 rho=78500
section default A=... I_yy=... I_zz=... I_T=...

# 2. Knoten und Stäbe
node N1 x=... z=...
node N2 x=... z=...
beam B1 N1 N2 material=default section=default

# 3. Lager
support N1 DX=true DZ=true RY=false
# ...

# 4. LATE: Neue Materialien hinzufügen - KEIN FEHLER!
material Stahl_JK E=210E9 G=80770e9 nu=0.25 rho=78500
material Stahl_JK2 E=210E9 G=80770e9 nu=0.25 rho=78500
section custom_1 A=...

# 5. Lasten
load distributed B1 direction=FZ value_start=10000 value_end=10000

# ... weitere Knoten/Stäbe/Lasten
```

### Warum funktioniert das?

- Das explizite `"default"` Material ermöglicht Stäben sicher, `material=default` zu verwenden
- Neue Materialien können später hinzugefügt werden ohne Konflikte
- MyFEM weiß immer eindeutig, welches Standard-Material verwendet werden soll

### Beispiel: Falsch → Richtig

**FALSCH (verursacht Fehler):**
```text
node N1 x=0 z=0
node N2 x=8 z=0
beam B1 N1 N2 material=default section=default
material stahl E=210E9 G=80770e9 nu=0.3 rho=78500  # <- FALSCH!
```

**RICHTIG (kein Fehler):**
```text
model 2D xz x=right z=down
material default E=210E9 G=80770e9 nu=0.3 rho=78500  # <- ZUERST!
section default A=... I_yy=... I_zz=... I_T=...

node N1 x=0 z=0
node N2 x=8 z=0
beam B1 N1 N2 material=default section=default

material stahl E=210E9 G=80770e9 nu=0.3 rho=78500  # <- SPÄTER, KEIN PROBLEM!
```

## Kurzzusammenfassung

- ✅ Immer: `material default` ZUERST definieren
- ✅ Später: Weitere Materialien hinzufügen (ohne Probleme)
- ❌ NIE: Neue Materialien vor dem Stäben ohne "default"
