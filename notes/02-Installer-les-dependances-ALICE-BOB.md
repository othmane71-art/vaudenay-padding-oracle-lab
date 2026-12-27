
## Étape 2 — Installer les dépendances sans accès Internet sur Alice/Bob

### 2.0 Le problème et la solution



|Besoin|Problème|Solution|
|---|---|---|
|Installer Python + `cryptography` (viennent d’Internet)|Pas de passerelle = pas d’Internet|Ajouter **temporairement** une 2e carte réseau NAT à Alice/Bob (donne Internet via l’hôte), puis **la retirer** une fois l’installation faite|
|Copier le zip + mes 3 scripts (fichiers locaux sur ton PC)|Pas besoin d’Internet, juste besoin d’un canal fichier|**Dossier partagé VMware** : ça passe par l’hyperviseur, pas par le réseau TCP/IP — ça fonctionne même si Alice/Bob restent totalement isolées|

C’est exactement ce que fait un vrai pentester/admin sur un réseau segmenté : une **fenêtre de connectivité contrôlée et temporaire** pour le patching, jamais une connexion permanente. Bon point à citer en soutenance.

---

### 2.1 Transférer les fichiers (zip + scripts) — sans réseau, via dossier partagé

#### Sur ton PC hôte (PowerShell)

```
New-Item -ItemType Directory -Force -Path "protocol-sec-cryptanalyse\projet\lab-share"Copy-Item "\protocol-sec-cryptanalyse\projet\padding_oracle_cbc.zip" "protocol-sec-cryptanalyse\projet\lab-share\"
```
![Pasted image 20261227163754.png](../screenshots/Pasted%20image%2020261227163754.png)

 `alice_server.py`, `bob_fetch.py`, `attacker_attack.py`.
![Pasted image 20261227163817.png](../screenshots/Pasted%20image%2020261227163817.png)

#### Activer le partage pour chaque VM (Alice, Bob, Kali) — VM éteinte ou allumée

Dans VMware Workstation :

1. Sélectionne la VM → **VM → Settings → Options → Shared Folders**
2. Coche **Always enabled**
3. **Add** → Host path = `protocol-sec-cryptanalyse\projet\lab-share` → Name = `labshare` → coche **Enable this share** → OK
vm-ALICE :
![Pasted image 20261227164342.png](../screenshots/Pasted%20image%2020261227164342.png)

vm-ATTACK :
![Pasted image 20261227170227.png](../screenshots/Pasted%20image%2020261227170227.png)

vm-BOB :
![Pasted image 20261227174924.png](../screenshots/Pasted%20image%2020261227174924.png)

#### Sur VM-Alice et VM-Bob (Windows) — accéder au partage

Il faut VMware Tools installé. Si pas encore fait :

- Menu VM → **Install VMware Tools** (monte un CD virtuel fourni avec Workstation, pas besoin d’Internet)
- Dans le guest : ouvre `D:\` (lecteur CD) → lance `setup64.exe` → Next/Next/Finish → **redémarre la VM**

VM-ALICE :
![Pasted image 20261227170711.png](../screenshots/Pasted%20image%2020261227170711.png)

vm-BOB :
![Pasted image 20261227175306.png](../screenshots/Pasted%20image%2020261227175306.png)



Puis, PowerShell dans le guest :

```
New-Item -ItemType Directory -Force -Path "C:\lab"Copy-Item -Recurse "\\vmware-host\Shared Folders\labshare\*" "C:\lab\"Expand-Archive -Path "C:\lab\padding_oracle_cbc.zip" -DestinationPath "C:\lab\"
```

Résultat attendu : `C:\lab\padding_oracle_cbc\padding_oracle_cbc\` avec `server\`, `client\`, `common\`, et tes scripts copiés dans `C:\lab\`. Déplace ensuite chaque script au bon endroit :

```
Move-Item "C:\lab\alice_server.py" "C:\lab\padding_oracle_cbc\padding_oracle_cbc\"
```
![Pasted image 20261227171210.png](../screenshots/Pasted%20image%2020261227171210.png)

```
Move-Item "C:\lab\bob_fetch.py" "C:\lab\padding_oracle_cbc\padding_oracle_cbc\"
```
![Pasted image 20261227175453.png](../screenshots/Pasted%20image%2020261227175453.png)
#### Sur VM-Kali — accéder au partage

```
sudo mkdir -p /mnt/hgfssudo vmhgfs-fuse .host:/ /mnt/hgfs -o subtype=vmhgfs-fuse,allow_otherls /mnt/hgfs/labshare
```

```
mkdir -p ~/labcp -r /mnt/hgfs/labshare/* ~/lab/cd ~/labunzip padding_oracle_cbc.zipcp attacker_attack.py padding_oracle_cbc/padding_oracle_cbc/
```
![Pasted image 20261227171716.png](../screenshots/Pasted%20image%2020261227171716.png)

---

### 2.2 Donner un accès Internet temporaire à Alice et Bob (pour Python + cryptography)

#### Ajouter une carte NAT temporaire

VM éteinte (recommandé) : **VM → Settings → Add → Network Adapter → NAT → Finish → OK**, puis redémarre la VM. Fais ça sur **Alice** et sur **Bob**.

vm-ALICE :
![Pasted image 20261227171854.png](../screenshots/Pasted%20image%2020261227171854.png)

vm-BOB : 


#### Vérifier l’accès Internet (dans le guest, PowerShell)

```
Get-NetAdapter
```

Tu dois voir une 2e carte. Puis :

```
Test-NetConnection 8.8.8.8 -Port 443
```

`TcpTestSucceeded : True` attendu.

#### Installer Python (silencieux)

```
Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.12.7/python-3.12.7-amd64.exe" -OutFile "$env:TEMP\python-installer.exe"
```

```
Start-Process -FilePath "$env:TEMP\python-installer.exe" -ArgumentList "/quiet InstallAllUsers=1 PrependPath=1" -Wait
```

Ouvre une **nouvelle** fenêtre PowerShell (pour recharger le PATH), vérifie :

```
python --version
```

vm-BOB, version python :
![Pasted image 20261227184138.png](../screenshots/Pasted%20image%2020261227184138.png)

vm-ALICE, version python & pip & installation de pip crypthography : 
![Pasted image 20261227184341.png](../screenshots/Pasted%20image%2020261227184341.png)

#### Sur VM-Alice SEULEMENT — installer cryptography

```
pip install cryptography
```


---

### 2.3 Retirer la carte NAT et revérifier l’isolement

Éteins la VM, puis : **VM → Settings → Network Adapter (le second, NAT) → Remove → OK**. Redémarre.

Vérification (PowerShell dans le guest) :

```
Get-NetAdapter
```

→ une seule carte doit rester (`VMnet14`).

```
Test-NetConnection 8.8.8.8 -Port 443 -WarningAction SilentlyContinue
```

→ doit échouer maintenant (`TcpTestSucceeded : False`).

Enfin, reconfirme que le réseau du lab fonctionne toujours :

```
ping 192.168.50.10ping 192.168.50.11
```
![Pasted image 20261227190327.png](../screenshots/Pasted%20image%2020261227190327.png)


![Pasted image 20261227190111.png](../screenshots/Pasted%20image%2020261227190111.png)

### Un dernier contrôle sur Bob

Confirme que le script est au bon endroit :

```
Test-Path "C:\lab\padding_oracle_cbc\padding_oracle_cbc\bob_fetch.py"
```

![Pasted image 20261227190356.png](../screenshots/Pasted%20image%2020261227190356.png)

