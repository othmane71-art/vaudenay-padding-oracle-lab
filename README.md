# Attaque de Vaudenay : simulation réseau sur 3 machines virtuelles

> Projet de cryptanalyse (protocoles de sécurité) : déchiffrement d'un message
> chiffré en **AES-CBC/PKCS#7, sans connaître la clé**, en exploitant un
> serveur qui révèle si le padding du texte déchiffré est valide
> (attaque de **Vaudenay, EUROCRYPT 2002**).
>
> Ce dépôt documente la **mise en œuvre pratique** de l'attaque, rejouée sur
> un vrai réseau à 3 machines virtuelles (VMware Workstation), en suivant la
> méthodologie d'un attaquant réel : **Reconnaissance → Interception → Exploitation**.

---

## 1. Architecture de la simulation

![Architecture de la simulation](docs/architecture.svg)

| Machine | OS | Rôle |
|---|---|---|
| **VM-Alice** | Windows 10 (`192.168.50.10`) | Détient la clé AES, chiffre un message et expose un oracle de padding vulnérable sur le réseau |
| **VM-Bob** | Windows 10 (`192.168.50.11`) | Destinataire légitime : récupère le message chiffré auprès d'Alice |
| **VM-Kali** | Kali Linux (`192.168.50.12`) | Attaquant : ne connaît **ni la clé, ni le port** d'Alice au départ |

Les 3 machines sont sur un réseau **VMware Host-only isolé** (`VMnet14`,
`192.168.50.0/24`, sans accès Internet ni passerelle vers l'hôte), pour
reproduire un segment réseau réaliste et cloisonné.

---

## 2. Contenu du dépôt

```
padding_oracle_cbc/          <- code source du projet (inchangé, voir §3)
│   ├── common/               padding PKCS#7 + AES-CBC "maison"
│   ├── server/               oracle vulnérable + contre-mesures + serveur TCP
│   ├── client/                l'attaque de Vaudenay + client réseau
│   ├── tests/                  5 fichiers de tests unitaires
│   ├── benchmark.py            évaluation statistique (100 essais, moyenne ± σ)
│   ├── gui/                    démos web/Tkinter (bonus pédagogique)
│   └── results/                rapport de benchmark généré
│
lab/                          <- scripts ajoutés pour la simulation réseau (nouveaux, n'altèrent aucun fichier du zip)
│   ├── alice_server.py         lance le serveur vulnérable sur le réseau (VM-Alice)
│   ├── bob_fetch.py            récupère le message chiffré (VM-Bob)
│   └── attacker_attack.py      exécute l'attaque depuis l'extérieur (VM-Kali)
│
docs/
│   └── architecture.svg        schéma de l'architecture réseau + phases d'attaque
│
notes/                        <- notes de manipulation (captures de commandes, observations) — à compléter
screenshots/                  <- captures d'écran des 3 VM pendant la simulation — à compléter
```

---

## 3. Ce que fait le code du projet (`padding_oracle_cbc/`)

### Le principe exploité

En AES-CBC, chaque bloc clair se calcule par :

```
P_i = D_K(C_i) XOR C_{i-1}
```

Si un attaquant peut **falsifier** `C_{i-1}` et observer si le padding
PKCS#7 du résultat déchiffré est valide, il apprend indirectement, octet
par octet, la valeur de `D_K(C_i)` — sans jamais inverser la clé `K`.

### Rôle de chaque fichier

| Fichier | Rôle |
|---|---|
| `common/padding.py` | PKCS#7 (`pad`/`unpad`/`is_valid_padding`) — c'est la redondance exploitée par l'oracle |
| `common/aes_cbc.py` | AES-CBC "maison" (ECB + XOR explicite) pour manipuler directement le bloc intermédiaire |
| `common/network_noise.py` | Simule latence/pertes réseau (utilisé par `benchmark.py`) |
| `server/vulnerable_server.py` | **L'oracle** : `query(iv, ciphertext) -> bool`, jamais le clair |
| `server/secure_server.py` | 3 variantes : encrypt-then-MAC, AES-GCM, oracle "naïf constant" (contre-mesures) |
| `server/tcp_server.py` | Expose les serveurs ci-dessus sur un vrai socket TCP |
| `client/attack.py` | **L'attaque de Vaudenay** (`decrypt_message`) — logique pure, aucune dépendance crypto |
| `client/tcp_oracle.py` | Traduit l'attaque en requêtes TCP réelles, avec retransmission sur bruit réseau |
| `tests/test_step1..5*.py` | Validation unitaire de chaque brique (31 tests, tous passants) |
| `benchmark.py` + `results/` | Mesure statistique : coût en requêtes, effet du bruit réseau, comparaison des contre-mesures |
| `gui/` | Démonstrations visuelles (web et Tkinter), optionnelles |

**Les 3 scripts de `lab/` n'ajoutent aucune logique d'attaque** : ils
importent et pilotent le code ci-dessus (`server/tcp_server.py`,
`client/attack.py`, `client/tcp_oracle.py`) pour le faire tourner sur un
vrai réseau à 3 machines au lieu d'une simulation en mémoire.

---

## 4. Déroulé de la simulation (point de vue attaquant)

### Phase 1 — Reconnaissance (active, détectable)

Depuis Kali, sans connaissance préalable autre que le sous-réseau :

```bash
sudo nmap -sn 192.168.50.0/24          # quelles machines existent ?
sudo nmap -p- -T4 --open 192.168.50.10 # quels ports Alice expose-t-elle ?
sudo nmap -sV -sC -p 47521 192.168.50.10  # identification du service (échoue : protocole maison)
```

**Résultat obtenu** : port `47521/tcp open unknown` — un protocole non
reconnu par les signatures standards, à côté des ports Windows habituels
(135, 139, 445).

### Phase 2 — Interception (passive, furtive)

Capture Wireshark (`tcp.port == 47521`) pendant que Bob récupère
légitimement le message d'Alice (`bob_fetch.py`). Extraction de l'échange
via *Follow → TCP Stream*.

**Valeurs interceptées lors de l'exécution documentée ici** :
```
IV         = de2fe39e113bb66e2cba7ae49e9c36d5
Ciphertext = 3e55d4ca548d16ce186035011da2c080179dc219e77bdf1c651f3b9b197dc2
             fee3132f539a8024bedaa92270768b0a19092a07a42f9fec4ae291e2a29bb49b3b
```

![Interception Wireshark depuis Kali — Follow TCP Stream (IV et ciphertext)](screenshots/Pasted%20image%2020261227210135.png)

### Phase 3 — Exploitation (active, très détectable)

Exécution de l'attaque de Vaudenay depuis Kali avec les valeurs
interceptées (`lab/attacker_attack.py`, qui appelle directement
`client/attack.py` du zip) :

```bash
python3 attacker_attack.py
```

**Résultat obtenu** :
```
Message recupere SANS la cle : b'Alice a Bob : RDV demain 15h au point convenu, code 7342.'
Requetes envoyees a l'oracle   : 16384
```

![Déchiffrement du message sans la clé depuis Kali (16 384 requêtes)](screenshots/Pasted%20image%2020261227210826.png)

Le message secret d'Alice a été reconstruit **intégralement et
correctement**, sans jamais avoir eu accès à la clé AES — uniquement en
observant 16 384 réponses booléennes (256 requêtes × 64 octets).

---

## 5. Reproduire la simulation

1. 3 VM VMware Workstation : Alice (Win10), Bob (Win10), Kali.
2. Réseau Host-only isolé `VMnet2` (`192.168.50.0/24`), IP statiques `.10`/`.11`/`.12`.
3. Copier `padding_oracle_cbc/` (inchangé) + le script correspondant de
   `lab/` sur chaque VM concernée (Alice, Bob, Kali).
4. Démarrer `alice_server.py` sur Alice.
5. Depuis Kali : reconnaissance nmap → capture Wireshark pendant que Bob
   lance `bob_fetch.py` → renseigner `IV_HEX`/`CT_HEX`/`PORT` interceptés
   dans `attacker_attack.py` → lancer l'attaque.

Détail complet, commandes et explication pédagogique de chaque étape :
voir `notes/` (à compléter avec les prises de notes de la session).

---

## 6. Contre-mesures (démontrées dans le zip, non rejouées en réseau ici)

| Contre-mesure | Fichier | Effet contre l'attaque |
|---|---|---|
| Encrypt-then-MAC (HMAC-SHA256 vérifié avant déchiffrement) | `server/secure_server.py::SecureEncryptThenMacServer` | Échec dès le 1er octet (`NoCandidateError`) |
| AES-GCM (chiffrement authentifié, pas de padding) | `server/secure_server.py::SecureGcmServer` | Notion même d'oracle de padding disparaît |
| Oracle "naïf constant" (réponse toujours identique) | `server/secure_server.py::NaiveConstantServer` | Aucun signal exploitable, attaque inefficace |

---

## 7. Références

- S. Vaudenay, *"Security Flaws Induced by CBC Padding — Applications to
  SSL, IPSEC, WTLS..."*, EUROCRYPT 2002.
- Notes manuscrites de la session : `notes/*.md` (à ajouter)
- Captures d'écran des 3 VM : `screenshots/*.png` (à ajouter)
