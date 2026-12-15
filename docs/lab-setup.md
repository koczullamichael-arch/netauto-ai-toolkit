# Lab-Setup (ohne Docker, ohne eigene Hardware)

Dieses Projekt braucht keine eigene Netzwerk-Hardware zum Entwickeln und
Demonstrieren. Zwei kostenlose Wege, echte (nicht gemockte) Geräte
anzusprechen:

## 1. Cisco: DevNet "Always-On" Sandbox

Cisco betreibt dauerhaft erreichbare IOS-XE-Testgeräte für genau diesen
Zweck – kein Antrag, keine Reservierung, kein eigenes Cisco-Abo nötig.

1. Kostenloses Konto auf `developer.cisco.com` anlegen.
2. Im DevNet-Sandbox-Katalog nach "IOS XE on CSR1000v – Always-On" (oder
   dem aktuellen Nachfolger-Namen) suchen.
3. Host, Port, Benutzername und Passwort von der Sandbox-Seite übernehmen
   – **diese Werte ändern sich gelegentlich**, hier nichts fest
   einprogrammieren, sondern zur Laufzeit aus der Umgebungsvariable lesen
   (siehe `inventory/devices.yaml.example`).
4. In `inventory/devices.yaml` eintragen, `password_env` auf z.B.
   `CISCO_SANDBOX_PASSWORD` setzen und die Variable lokal exportieren:

   ```bash
   export CISCO_SANDBOX_PASSWORD="<von der Sandbox-Seite>"
   ```

Damit lässt sich `netauto backup-all` und `netauto audit` gegen ein echtes
IOS-XE-Gerät fahren, ohne jemals eigene Hardware anzufassen.

## 2. Mikrotik: CHR (Cloud Hosted Router) lokal via UTM

Ohne Docker ist UTM (kostenlos, Apple Silicon & Intel) der einfachste Weg,
RouterOS lokal zu virtualisieren:

1. UTM installieren: `brew install --cask utm` (oder von mac.getutm.app).
2. CHR-Image laden: <https://mikrotik.com/download> → "Cloud Hosted
   Router" → `.img`-Variante.
3. In UTM eine neue VM anlegen ("Virtualize" → "Other"), das `.img` als
   Boot-Disk einbinden, 256 MB RAM reichen für Testzwecke.
4. VM starten, Netzwerkmodus auf "Bridged" stellen, damit das Gerät eine
   erreichbare IP im lokalen Netz bekommt (per DHCP oder `/ip address add`
   in der RouterOS-Konsole).
5. Trial-Lizenz ist beim ersten Start automatisch aktiv (bandbreitenbegrenzt
   nach 24h, für Automatisierungs-Tests aber ausreichend).
6. SSH-Zugang und ein Passwort für den `admin`-User setzen:

   ```
   /user set admin password=<dein-passwort>
   /ip service set ssh disabled=no
   ```

7. In `inventory/devices.yaml` eintragen (`device_type: mikrotik_routeros`),
   `password_env` z.B. `MIKROTIK_PASSWORD` setzen und exportieren.

## Alternative: alles in der Cloud

Wer lieber nichts lokal virtualisiert: ein 2-€-VM bei Hetzner/DigitalOcean
reicht, um CHR dort zu starten (CHR läuft auf praktisch jedem KVM-Host),
und die Cisco-Sandbox ist ohnehin schon extern gehostet. Damit lässt sich
das komplette Lab auch von einem Laptop ohne Virtualisierungsfähigkeiten
aus bedienen – relevant, falls das Projekt später z.B. von unterwegs
weiterentwickelt werden soll.
