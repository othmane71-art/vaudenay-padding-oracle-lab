
## Étape 4 — Interception de l'échange légitime Alice↔Bob

### 4.1 Lancer la capture Wireshark sur Kali (AVANT que Bob ne se connecte)

```
sudo wireshark &
```

Dans la fenêtre Wireshark :

- Filtre de capture : interface associée à `192.168.50.12` (celle sur `VMnet14`).
- Filtre d'affichage une fois la capture lancée : `tcp.port == 47521`
- Clique **Start** (icône requin bleu).

**Logique métier** : contrairement au sondage manuel de tout à l'heure (où **Kali lui-même** interrogeait Alice), ici Kali reste **totalement passif** — il n'envoie rien, il écoute seulement. C'est la nuance essentielle entre reconnaissance active (nmap, `nc`) et interception passive (sniffing) : cette deuxième phase est indétectable par Alice ou Bob, contrairement au scan nmap qui, lui, laisse des traces (connexions TCP visibles dans les logs d'Alice).

### 4.2 Faire passer Bob (le vrai échange à intercepter)

Sur VM-Bob :

```
cd C:\lab\padding_oracle_cbc\padding_oracle_cbc
python bob_fetch.py
```
![Pasted image 20261227205808.png](../screenshots/Pasted%20image%2020261227205808.png)
**Logique métier** : c'est **cet échange précis**, entre deux parties légitimes qui ne savent pas qu'elles sont observées, que Kali doit intercepter — pas son propre sondage `GET` de l'étape 3 (qui prouvait juste que le protocole était compris, mais Kali n'est pas censé normalement dialoguer directement avec Alice dans un vrai scénario MITM : il écoute la conversation d'autrui).

### 4.3 Arrêter la capture et extraire IV + ciphertext

Dans Wireshark : bouton **Stop** (carré rouge).
![Pasted image 20261227205925.png](../screenshots/Pasted%20image%2020261227205925.png)
- Clic droit sur un paquet du flux TCP (port 47521, entre `.10` et `.11`) → **Follow → TCP Stream**.
- Tu dois voir : Bob envoie `GET`, Alice répond une ligne `xxxxxxxx:yyyyyyyy` — identique dans la forme à ce que tu as vu à l'étape 3, mais cette fois c'est le **vrai** message chiffré destiné à Bob (pas une réponse à ta propre sonde).
![Pasted image 20261227210135.png](../screenshots/Pasted%20image%2020261227210135.png)
- Copie l'IV (avant `:`) et le ciphertext (après `:`).

**Logique métier** : c'est la différence entre "savoir qu'un protocole existe" (étape 3) et "voler une donnée réelle en transit" (étape 4) — exactement les deux phases distinctes d'une vraie attaque MITM.

==🟢Interception réussie — Wireshark a bien capturé l'échange légitime, et les valeurs concordent exactement avec ce que Bob a reçu. L'attaquant tient maintenant tout ce qu'il lui faut.==

