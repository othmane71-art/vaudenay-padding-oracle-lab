## Étape 0 — Roadmap de la simulation

### Scénario complet (chaîne d'attaque réaliste)

```
VM-Alice (Win10)  ────chiffre & expose────►  port TCP inconnu de l'attaquant
VM-Bob   (Win10)  ────récupère le message────►  échange visible sur le câble
VM-Kali  (attaquant) :
   1. RECONNAISSANCE  → nmap : quel port écoute chez Alice ?
   2. INTERCEPTION    → Wireshark : sniffer l'échange Alice↔Bob, voler IV+ciphertext
   3. EXPLOITATION    → code du zip (client/attack.py + client/tcp_oracle.py) :
                         interroger l'oracle d'Alice des milliers de fois
                         et reconstruire le clair SANS la clé
```

C'est la vraie méthodologie d'un pentest : **Recon → Sniff → Exploit**. Seule l'étape 3 utilise le code du zip ; les étapes 1-2 utilisent les outils standards de Kali (nmap, Wireshark) — c'est normal et réaliste, un attaquant ne « code » jamais la reconnaissance lui-même.

### Rôles et machines

|VM|OS|Rôle|Installe|
|---|---|---|---|
|**VM-Alice**|Windows 10|Détient la clé, chiffre, expose l'oracle sur un port **non communiqué**|Python 3 + `pip install cryptography`|
|**VM-Bob**|Windows 10|Destinataire légitime, récupère le message chiffré|Python 3 (rien d'autre)|
|**VM-Kali**|Kali Linux|Attaquant : nmap → Wireshark → script d'exploitation du zip|Rien à installer (nmap, Wireshark, Python3 déjà présents)|

### Ce qui change par rapport à avant (important)

- Le port d'écoute d'Alice n'est **plus 9999 et plus connu à l'avance** : l'attaquant doit le découvrir par scan.
- Côté Kali, on n'a besoin **que** de client/attack.py, client/tcp_oracle.py et common/padding.py du zip — pas de `cryptography`, pas de `server/`.
- Le pare-feu Windows sur Alice doit laisser passer la connexion (sinon le scan ne verra jamais le port ouvert — c'est volontaire pour le lab, je le signale comme point réaliste plus bas).

### Budget temps indicatif (~3h)

1. Réseau VMware — 20 min
2. Préparation des 3 VM — 30 min
3. Démarrage Alice — 5 min
4. Reconnaissance nmap depuis Kali — 15 min
5. Capture Wireshark + passage de Bob — 15 min
6. Extraction IV/ciphertext — 15 min
7. Lancement de l'attaque (le zip) — 15–40 min selon longueur du message
8. Vérification + lecture « cas réel » — 20 min  
    _(marge ~30-45 min)_

---

Je passe à l'étape 1 (réseau) et je te fournis les scripts mis à jour (port caché, adaptés Kali) juste après.

### Guide attaque réseau Recon→Sniff→Exploit

## Étape 1 — Réseau VMware (20 min)

1. `Edit → Virtual Network Editor` → crée un réseau **Host-only**, ex. `VMnet2`, sous-réseau `192.168.50.0/24`, **DHCP désactivé** (IP statiques pour que le scan nmap cible une IP connue).
2. Sur **Alice** et **Bob** (Windows 10) : Paramètres réseau → IPv4 statique.
    - Alice : `192.168.50.10 / 255.255.255.0`
    - Bob : `192.168.50.11 / 255.255.255.0`
3. Sur **Kali** : configure l'interface sur le même `VMnet2`, IP statique `192.168.50.12` (`ip addr add 192.168.50.12/24 dev eth0` ou via NetworkManager).
4. Vérifie : `ping 192.168.50.10` depuis Kali, `ping 192.168.50.12` depuis Alice.

> **Pourquoi ça marche pour sniffer** : un réseau Host-only/Custom VMware se comporte comme un hub logiciel — le trafic Alice↔Bob est naturellement visible par Kali sur ce même vmnet, sans ARP spoofing à faire.

---

## Étape 2 — Préparer les 3 VM (30 min)

#### VM-Alice (Windows 10)

- Installe Python 3 (python.org), coche "Add to PATH".
- `pip install cryptography`
- Extrais `padding_oracle_cbc.zip` tel quel, ex. dans `C:\lab\`.
- **Important** : au premier lancement du serveur, Windows Defender affichera une popup _"Autoriser l'accès de Python ?"_ → coche **Réseaux privés** → Autoriser l'accès. Sans ça, nmap ne verra jamais le port depuis Kali (c'est volontaire pour le lab, et c'est exactement ce qui se passe en vrai : un service mal exposé/firewall mal configuré = port visible).

#### VM-Bob (Windows 10)

- Installe Python 3 seul, rien d'autre.
- Extrais le même zip dans `C:\lab\`.

#### VM-Kali

- nmap, Wireshark, Python 3 sont déjà installés.
- Extrais le zip, ex. dans `~/lab/`. Tu n'as besoin que de `client/` et `common/` (ignore `server/`, `gui/`, `benchmark.py` — pas de `cryptography` nécessaire côté attaquant, exactement comme en vrai : l'attaquant n'a jamais la clé ni le code serveur).

Je te donne maintenant les 3 scripts mis à jour (port caché, adaptés à ce scénario).

Scripts v2 (port caché, adapté Alice/Bob Win10 + Kali) — à copier dans padding_oracle_cbc/padding_oracle_cbc/ de chaque VM

pyalice_server.py1.8 kB
pybob_fetch.py1.3 kB
pyattacker_attack.py2.2 kB

## Étape 3 — Démarrer Alice (5 min)

Sur VM-Alice :

python alice_server.py

Autorise la popup pare-feu Windows (**réseau privé**). Alice écoute maintenant sur `0.0.0.0:47521`, mais **tu ne donnes pas ce numéro à l'équipe Kali** — c'est précisément ce que la reconnaissance va découvrir.

---

## Étape 4 — Reconnaissance réseau depuis Kali (15 min)

#### 4.1 Scan de découverte (confirmer que la machine existe)

nmap -sn 192.168.50.0/24

#### 4.2 Scan complet des ports (trouver le port ouvert)

nmap -p- -T4 --open 192.168.50.10

Sur un `VMnet` host-only, un scan des 65535 ports prend généralement 1 à 3 minutes (latence quasi nulle). Tu devrais voir une seule ligne, par exemple :

47521/tcp open  unknown

#### 4.3 Tentative d'identification du service (réalisme)

nmap -sV -sC -p 47521 192.168.50.10

Le service apparaîtra comme `unknown` — le serveur ne renvoie rien tant qu'on ne lui envoie pas une ligne qu'il comprend (pas de bannière). **C'est réaliste** : nmap ne devine pas le protocole applicatif maison, il faut l'observer en traite réel (→ Wireshark, étape suivante).

> Optionnel pour creuser (sans casser la neutralité du scénario) : `echo "GET" | nc 192.168.50.10 47521` renverra `iv_hex:ciphertext_hex` — montre qu'un attaquant peut aussi sonder directement le port à la main une fois trouvé.

Note le port trouvé, tu le mettras dans `attacker_attack.py` (variable `PORT`).

---

## Étape 5 — Capture Wireshark puis passage de Bob (15 min)

#### 5.1 Sur Kali — lance la capture AVANT que Bob ne se connecte

sudo wireshark &

Filtre `tcp.port == 47521` (remplace par le port trouvé), interface = celle sur `VMnet2`, clique **Start**.

(Alternative sans GUI : `sudo tcpdump -i eth0 -A -s0 "tcp port 47521" -w capture.pcap`)

#### 5.2 Sur VM-Bob — récupère le message

python bob_fetch.py

Bob affiche l'IV et le ciphertext — cet échange vient d'être capturé par Kali.

---

## Étape 6 — Extraire IV et ciphertext depuis Wireshark (15 min)

1. Dans Wireshark, clic droit sur un paquet du flux → **Follow → TCP Stream**.
2. Tu verras le texte brut échangé : Bob envoie `GET`, Alice répond une ligne `xxxxxxxx...:yyyyyyyy...` (hex `iv:ciphertext`).
3. Copie ces deux valeurs dans `attacker_attack.py` (`IV_HEX`, `CT_HEX`), et le port trouvé à l'étape 4 dans `PORT`.

**Point pédagogique "cas réel"** : si ce trafic était en TLS (HTTPS), tu ne verrais que du binaire chiffré illisible dans ce flux — c'est justement pour ça qu'un vrai padding oracle historique (ex. attaques contre SSL/IPSEC citées par Vaudenay) s'est joué _après_ un premier déchiffrement de couche transport, ou sur des protocoles/applications qui n'utilisaient pas TLS correctement. Ici, le protocole texte en clair du zip simule cette situation pour l'exercice.

---

## Étape 7 — Lancer l'attaque (le code du zip) (15–40 min)

Sur VM-Kali :

python3 attacker_attack.py

Il va :

- se connecter directement au port `47521` d'Alice (abus **actif** de l'oracle, distinct de la capture passive précédente),
- envoyer jusqu'à 256 requêtes par octet (client/attack.py, inchangé),
- afficher le message reconstruit **sans jamais avoir eu la clé**.

---

## Étape 8 — Vérification et lecture "cas réel" (20 min)

- Compare le résultat affiché par Kali avec `SECRET_MESSAGE` dans `alice_server.py` (VM-Alice) : ils doivent être identiques.
- Points à retenir pour un vrai incident :
    - **Recon** (nmap) a révélé un port TCP sans bannière → signal d'alerte en vrai (service non standard exposé).
    - **Sniff** n'a marché que parce que le protocole est en clair — en production, TLS empêcherait cette étape précise, mais pas forcément l'attaque si le padding oracle est côté applicatif après déchiffrement TLS (ex. un champ chiffré dans le body).
    - **Exploit** a nécessité ~des milliers de requêtes identiques vers le même port en quelques secondes/minutes → très détectable par un IDS/WAF ou un simple rate-limiting, contrairement à une attaque passive.
    - Contre-mesure démontrée dans le zip (server/secure_server.py, `mode="etm"`) : rejouable optionnellement si le temps le permet, en changeant `mode="vulnerable"` → `mode="etm"` dans `alice_server.py` et en adaptant `attacker_attack.py` pour montrer l'échec (`NoCandidateError`).