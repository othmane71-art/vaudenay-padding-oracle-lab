# Guide de démonstration — Attaque de Vaudenay (devant ton professeur)

---

## Partie A — Comprendre le zip : à quoi il sert et pourquoi chaque fichier existe

### A.1 L'idée générale (à dire en intro, 1 min)

> "Ce projet implémente et démontre l'attaque de **Vaudenay (2002)** : comment déchiffrer un message chiffré en **AES-CBC/PKCS#7 sans connaître la clé**, en exploitant un serveur qui répond juste 'padding valide' ou 'padding invalide' après déchiffrement. Cette simple information binaire, répétée des centaines de fois, suffit à reconstruire tout le message en clair."

**Le principe mathématique en une phrase** : en CBC, chaque bloc clair `P_i` se calcule par `P_i = D_K(C_i) XOR C_{i-1}`. Si on peut manipuler `C_{i-1}` (le bloc précédent) et observer si le padding du résultat est valide, on apprend indirectement un octet de `D_K(C_i)` — sans jamais inverser `D_K` nous-mêmes.

### A.2 Utilité de chaque fichier (à présenter en montrant l'arborescence)

|Fichier/dossier|Rôle|Pourquoi il existe|
|---|---|---|
|`common/padding.py`|Implémente PKCS#7 (`pad`/`unpad`/`is_valid_padding`)|C'est **la faille elle-même** : la redondance "valeur de l'octet = nombre d'octets de bourrage" est ce que l'oracle expose|
|`common/aes_cbc.py`|AES-CBC "maison" (ECB + XOR explicite, pas le mode CBC tout fait de la lib)|Permet de manipuler directement le bloc intermédiaire `D_K(C_i)`, exactement ce que l'attaque reconstruit|
|`common/network_noise.py`|Simule latence/pertes réseau|Sert uniquement pour le `benchmark.py` (mesurer la robustesse réseau), pas utilisé dans notre démo live|
|`server/vulnerable_server.py`|**Le cœur de la faille** : `query(iv, ciphertext) -> bool`|C'est littéralement l'oracle de padding — jamais le clair, juste un booléen|
|`server/secure_server.py`|3 variantes : `SecureEncryptThenMacServer`, `SecureGcmServer`, `NaiveConstantServer`|Démontre les **contre-mesures** (MAC avant déchiffrement, AEAD, oracle non-informatif)|
|`server/tcp_server.py`|Expose les serveurs ci-dessus sur un vrai socket TCP|Sans ce fichier, tout resterait en mémoire Python — ici, c'est un vrai serveur réseau, comme dans notre VM Alice|
|`client/attack.py`|**L'attaque de Vaudenay elle-même** : `decrypt_message()`|Le seul fichier qui contient la logique d'exploitation — aucune dépendance crypto, juste de la logique|
|`client/tcp_oracle.py`|Traduit l'attaque en vraies requêtes TCP (avec retries sur bruit réseau)|C'est ce qui fait le pont entre l'algorithme pur et le "vrai" réseau de nos VM|
|`tests/test_step1..5*.py`|Valident chaque brique indépendamment (padding, oracle, attaque, contre-mesures, réseau)|Preuve de robustesse — utile si le professeur demande "comment sais-tu que ça marche vraiment ?"|
|`benchmark.py` + `results/`|Mesure statistique (100 essais, moyenne ± écart-type) : nb de requêtes, durée, effet du bruit, comparaison des 3 serveurs|Démontre la **rigueur scientifique** de l'évaluation, pas juste "ça marche une fois"|
|`gui/demo.html`, `gui/tkinter_app.py`|Visualisations pédagogiques (web et bureau)|Optionnel pour la démo — à montrer seulement si le temps le permet, en plus du scénario VM|

### A.3 Ce que TON scénario ajoute par rapport au zip de base

**Important à dire au professeur** : les 3 scripts `alice_server.py`, `bob_fetch.py`, `attacker_attack.py` ne font **pas partie du zip original** — ce sont de simples lanceurs que tu as écrits, qui importent et utilisent le code du zip **sans en modifier une seule ligne**. Ils transforment la démonstration "en mémoire" du zip en un vrai scénario réseau à 3 machines.

---

## Partie B — Script de démonstration en direct (minuté)

**Avant de commencer** (hors présentation, à faire en amont) : vérifie que les 3 VM sont démarrées, réseau `VMnet2` opérationnel, et que tu as les fenêtres suivantes prêtes à être affichées côte à côte si possible :

- Alice : terminal prêt (`cd C:\lab\padding_oracle_cbc\padding_oracle_cbc`)
- Bob : terminal prêt (même chemin)
- Kali : terminal + Wireshark fermé (on l'ouvrira en direct)

### B.1 Introduction (2 min) — contexte

> "Je vais simuler une vraie attaque réseau en 3 phases, comme le ferait un attaquant réel : **reconnaissance, interception, exploitation**. J'ai 3 machines virtuelles : Alice (qui détient la clé et chiffre), Bob (le destinataire légitime), et Kali (l'attaquant, qui ne connaît ni la clé ni même le port au départ)."

Montre le schéma réseau : `192.168.50.10 (Alice)`, `.11 (Bob)`, `.12 (Kali)`, réseau isolé Host-only — précise bien que **l'attaquant n'a pas plus d'accès que ce qu'un vrai attaquant réseau aurait**.

### B.2 Démarrer le serveur vulnérable (Alice) — 1 min

```powershell
cd C:\lab\padding_oracle_cbc\padding_oracle_cbc
python alice_server.py
```

**Ce que tu dis** : "Alice fait tourner `server/vulnerable_server.py` du zip, exposé en TCP par `tcp_server.py`. Elle a chiffré un message secret et attend des connexions. Je ne vais **pas** révéler ce message à l'écran maintenant — on le découvrira via l'attaque, à la fin."

### B.3 Phase 1 — RECONNAISSANCE (point de vue attaquant) — 3 min

**Ce que tu dis en intro de cette phase** : "Je me mets maintenant à la place de l'attaquant. Je ne sais rien d'Alice, ni son IP exacte avec certitude, ni surtout le port qu'elle utilise — c'est volontairement un port non-standard."

```bash
sudo nmap -sn 192.168.50.0/24
```

> "Je découvre d'abord quelles machines existent sur le réseau."

```bash
sudo nmap -p- -T4 --open 192.168.50.10
```

> "Je scanne tous les ports possibles d'Alice. [Attendre ou pré-enregistrer si trop long] Résultat : un port `47521` répond, en plus des ports Windows standards (RPC, SMB) qui n'ont aucun intérêt."

```bash
sudo nmap -sV -sC -p 47521 192.168.50.10
```

> "nmap n'identifie pas le service — `unknown` — car c'est un protocole fait maison. Les outils automatiques ont leurs limites : il faut observer le trafic réel."

**Point de vue attaquant à souligner** : _"À ce stade, en situation réelle, je n'ai AUCUNE garantie que ce port est exploitable. Je sais juste qu'il existe. C'est l'étape suivante — l'observation du trafic — qui va me révéler le protocole."_

### B.4 Phase 2 — INTERCEPTION (point de vue attaquant) — 3 min

```bash
sudo wireshark &
```

Filtre : `tcp.port == 47521` → **Start**.

> "Je me mets maintenant en écoute passive — je ne touche à rien, je n'envoie rien, j'attends juste qu'une communication légitime passe sur le câble."

Sur Bob :

```powershell
python bob_fetch.py
```

> "Bob, qui ne se doute de rien, récupère le message chiffré d'Alice — c'est un échange parfaitement normal entre deux parties légitimes."

Retour Kali : **Stop** la capture → clic droit sur le paquet → **Follow → TCP Stream**.

> "Et voilà : j'ai intercepté l'IV et le ciphertext exact qu'Alice a envoyé à Bob, sans jamais me faire remarquer. Si ce trafic était chiffré en TLS, je ne verrais ici que du binaire illisible — c'est tout l'enjeu du transport sécurisé en vrai."

**Point de vue attaquant à souligner** : _"Cette phase est indétectable. Rien dans les logs d'Alice ou de Bob ne montre que j'ai regardé. C'est la phase la plus 'furtive' de toute l'attaque."_

### B.5 Phase 3 — EXPLOITATION (point de vue attaquant) — 3-5 min

```bash
nano attacker_attack.py
```

→ renseigner `PORT`, `IV_HEX`, `CT_HEX` interceptés.

```bash
python3 attacker_attack.py
```

> "Maintenant je passe à l'action : j'utilise directement le code `client/attack.py` du zip — l'implémentation fidèle de l'attaque de Vaudenay. Il va envoyer jusqu'à 256 requêtes par octet au serveur d'Alice, chacune testant un octet falsifié différent, et observer uniquement la réponse booléenne."

Pendant que ça tourne, **montre la console d'Alice en parallèle** (si possible sur un second écran/fenêtre) :

> "Regardez la console d'Alice : une rafale de connexions quasi-simultanées. **Contrairement à l'interception, cette phase EST détectable** — un vrai système de détection d'intrusion (IDS) ou un simple rate-limiting bloquerait ou alerterait sur ce comportement."

Résultat affiché :

```
Message recupere SANS la cle : b'Alice a Bob : RDV demain 15h au point convenu, code 7342.'
Requetes envoyees a l'oracle   : 16384
```

> "Le message secret d'Alice est reconstruit **intégralement, sans jamais avoir eu accès à la clé AES**. C'est la démonstration complète de la faille."

### B.6 Vérification (1 min)

Montre `alice_server.py` et la variable `SECRET_MESSAGE` → compare avec le résultat affiché par Kali, caractère par caractère.

### B.7 Conclusion — contre-mesures (2 min, optionnel si le temps le permet)

> "Le zip propose 2 contre-mesures testées dans `server/secure_server.py` : **encrypt-then-MAC** (vérifier un HMAC avant tout déchiffrement) et **AES-GCM** (chiffrement authentifié, plus de padding du tout). Je peux montrer que la même attaque échoue totalement contre ces versions corrigées."

Si tu veux le faire en live : change `mode="vulnerable"` → `mode="etm"` dans `alice_server.py`, relance, puis relance l'attaque → elle échouera avec `NoCandidateError` dès le premier octet (comme déjà vérifié en amont dans ce fil).

---

## Partie C — Questions probables du professeur (prépare tes réponses)

|Question|Réponse courte|
|---|---|
|Pourquoi exactement 256 requêtes/octet et pas moins ?|Le code teste exhaustivement les 256 valeurs pour détecter les cas ambigus (candidats multiples sur le dernier octet d'un bloc) ; s'arrêter au 1er succès donnerait ~128 req/octet en moyenne|
|Pourquoi le port est-il "unknown" pour nmap ?|C'est un protocole texte maison (pas HTTP/SSH/etc.), nmap ne reconnaît que les signatures de services standards|
|Qu'est-ce qui rend cette attaque indétectable/détectable ?|L'interception (Wireshark) est passive donc indétectable ; l'exploitation (16 384 requêtes rapprochées) est très détectable via IDS/rate-limiting|
|Et si le trafic avait été en HTTPS ?|L'interception Wireshark n'aurait montré que du binaire chiffré — il aurait fallu casser ou contourner TLS en amont, ce qui est une tout autre attaque|
|Comment corriger la faille ?|Encrypt-then-MAC (vérifier l'intégrité avant déchiffrement) ou AEAD (AES-GCM) — les deux sont implémentés et testés dans `secure_server.py`|
|As-tu modifié le code du zip pour cette démo ?|Non — seuls 3 petits scripts lanceurs ont été ajoutés (`alice_server.py`, `bob_fetch.py`, `attacker_attack.py`), qui importent le code existant sans le modifier|

---

Veux-tu que je te prépare aussi une version **imprimable (PDF/Word)** de ce guide pour l'avoir sous les yeux pendant la présentation, ou ce format texte te suffit ?