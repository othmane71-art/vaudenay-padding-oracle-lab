
### 1.1 Caractéristiques des VM à créer

|VM|OS|RAM|Disque|vCPU|
|---|---|---|---|---|
|VM-Alice|Windows 10|4 Go|40 Go|2|
|VM-Bob|Windows 10|2 Go|40 Go|1|
|VM-Kali|Kali Linux (ISO officielle)|4 Go|40 Go|2|

Crée-les normalement dans VMware Workstation (`File → New Virtual Machine`) avec tes ISO. **Ne lance pas encore l'installation du réseau** — on fait d'abord le commutateur virtuel.

vm-ALICE : ![[Pasted image 20261225134958.png]]

vm-BOB : ![[Pasted image 20261225135039.png]]


---

### 1.2 Créer le réseau Host-only (une seule fois, dans VMware)

**Pourquoi** : un réseau Host-only isole les 3 VM dans leur propre segment, sans toucher ton réseau Wi-Fi réel, et il se comporte comme un hub (tout le monde voit le trafic de tout le monde) — indispensable pour que Kali puisse sniffer.

1. Menu VMware Workstation → **Edit → Virtual Network Editor**.
2. Clique **Change Settings** (droits admin requis).
3. Clique **Add Network** → choisis un nom libre, ex. `VMnet2`.
4. Coche **Host-only** (PAS de connexion au réseau physique, PAS de NAT).
5. **Décoche** "Use local DHCP service to distribute IP addresses to VMs" (on met des IP statiques nous-mêmes).
6. Renseigne le sous-réseau : `Subnet IP: 192.168.50.0`, `Subnet mask: 255.255.255.0`.
7. **Apply → OK**.

![[Pasted image 20261225134201.png]]

vm-attaquant : ![[Pasted image 20261225135339.png]]

---

### 1.3 Attacher les 3 VM à ce réseau

Pour **chacune** des 3 VM (VM éteinte) :

1. Clic droit sur la VM → **Settings → Network Adapter**.
2. Sélectionne **Custom: Specific virtual network** → choisis `VMnet14`.
3. **OK**, puis démarre la VM.

---

### 1.4 Configuration réseau — VM-Alice (Windows 10)

Démarre Alice, ouvre **PowerShell en Administrateur**.

#### Étape a — identifier le nom de la carte réseau

```
Get-NetAdapter
```

Note le nom affiché dans la colonne `Name` (souvent `Ethernet0` ou `Ethernet`). Remplace `"Ethernet0"` ci-dessous par cette valeur exacte.

#### Étape b — fixer l'IP statique

```
New-NetIPAddress -InterfaceAlias "Ethernet0" -IPAddress 192.168.50.10 -PrefixLength 24
```

#### Étape c — vérifier

```
Get-NetIPAddress -InterfaceAlias "Ethernet0" -AddressFamily IPv4
```

Tu dois voir `192.168.50.10`.

> Si la commande `New-NetIPAddress` refuse car une IP DHCP existe déjà, fais d'abord :
> 
> Set-NetIPInterface -InterfaceAlias "Ethernet0" -Dhcp Disabled
> 
> puis relance l'étape b.

![[Pasted image 20261225145905.png]]

---

### 1.5 Configuration réseau — VM-Bob (Windows 10)

Même procédure, IP différente. : 192.168.50.11/24

![[Pasted image 20261225150204.png]]

---

### 1.6 Configuration réseau — VM-Kali

Démarre Kali, ouvre un terminal.

#### Étape a — identifier l'interface

ip link show

Note le nom (souvent `eth0`).

#### Étape b — fixer l'IP statique (méthode rapide, non persistante au reboot — suffisant pour le lab)

```
sudo ip addr add 192.168.50.12/24 dev eth0
sudo ip link set eth0 up
```

#### Étape c — vérifier

ip addr show eth0

Tu dois voir `192.168.50.12/24`.

> **Si tu veux que ça survive à un redémarrage** (optionnel), utilise plutôt NetworkManager :
> 
> sudo nmcli con mod "Wired connection 1" ipv4.addresses 192.168.50.12/24
> sudo nmcli con mod "Wired connection 1" ipv4.method manual
> sudo nmcli con up "Wired connection 1"
> 
> (adapte le nom de connexion donné par `nmcli con show`.)

![[Pasted image 20261225141813.png]]

---

### 1.7 Vérifier que les 3 VM se voient

Depuis **Kali** :

ping -c 3 192.168.50.10
ping -c 3 192.168.50.11
![[Pasted image 20261225154601.png]]

Depuis **Alice (PowerShell)** :

ping 192.168.50.11
ping 192.168.50.12
![[Pasted image 20261225155024.png]]

Depuis **Bob (PowerShell)** :

ping 192.168.50.10
ping 192.168.50.12
![[Pasted image 20261225155104.png]]


---

### 1.8 Ce qu'on garde pour la suite

| VM    | IP fixée        |
| ----- | --------------- |
| Alice | `192.168.50.10` |
| Bob   | `192.168.50.11` |
| Kali  | `192.168.50.12` |
