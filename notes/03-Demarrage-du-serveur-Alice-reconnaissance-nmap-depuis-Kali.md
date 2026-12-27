
## Étape 3 — Démarrage du serveur Alice + reconnaissance nmap depuis Kali

### 3.1 Démarrer le serveur sur VM-Alice

```
cd C:\lab\padding_oracle_cbc\padding_oracle_cbc
python alice_server.py
```
![Capture d'écran 2026-12-27 180809.png](../screenshots/Capture%20d'%C3%A9cran%202026-12-27%20180809.png)

**Logique métier** : tu simules un serveur d'entreprise mal sécurisé (un serveur qui chiffre des échanges mais expose un comportement observable sur le padding). En vrai, ce serait une application web, un VPN ou un service propriétaire — ici c'est un service TCP maison, volontairement vulnérable, qui tourne en tâche de fond comme n'importe quel service de production.

Une popup pare-feu Windows va apparaître → **Autoriser l'accès** (réseaux privés).

**Logique métier** : c'est le moment exact où, dans la vraie vie, un administrateur système ouvre (volontairement ou par erreur) un port sortant vers l'extérieur de sa machine. C'est cette décision — légitime en apparence — qui crée la surface d'attaque que Kali va exploiter. Rien à voir avec une faille Windows : c'est une décision de configuration.

Garde cette fenêtre ouverte, le serveur doit continuer de tourner pour toute la suite du lab.

---

### 3.2 Confirmer que le service écoute bien (optionnel, sur Alice)

Dans une **autre** fenêtre PowerShell sur Alice :

```
netstat -ano | findstr LISTENING | findstr 47521
```
![Pasted image 20261227191134.png](../screenshots/Pasted%20image%2020261227191134.png)
**Logique métier** : avant même de penser à l'attaquant, tu te mets à la place de l'administrateur qui doit savoir ce que sa propre machine expose. C'est le réflexe d'audit de sécurité basique ("qu'est-ce qui écoute sur mon serveur ?") — un administrateur sérieux ferait ce contrôle _avant_ qu'un attaquant ne le fasse à sa place.

---

### 3.3 Reconnaissance passive — découverte de l'hôte (VM-Kali)

```
sudo nmap -sn 192.168.50.0/24
```

**Logique métier** : c'est la toute première étape d'un vrai pentest externe ou interne — **avant** de chercher des failles, l'attaquant doit d'abord savoir _quelles machines existent_ sur le segment réseau. Il n'a reçu aucune information préalable sur Alice : il part d'un sous-réseau entier, pas d'une IP connue à l'avance (même si dans ton lab tu connais déjà l'IP, fais comme si tu ne la connaissais pas, et observe les 3 hôtes qui répondent).

---

### 3.4 Reconnaissance active — scan complet des ports sur Alice

```
sudo nmap -p- -T4 --open 192.168.50.10
```
![Pasted image 20261227195701.png](../screenshots/Pasted%20image%2020261227195701.png)
**Logique métier** : une fois la cible identifiée, l'attaquant cherche sa **surface d'attaque exploitable** : quels services (ports) sont ouverts. C'est une étape totalement différente de la précédente — ici on ne regarde plus "qui existe" mais "qu'est-ce qui est exposé chez cette machine précise". En vrai, un attaquant scanne souvent les 65 535 ports (pas juste les ports connus) justement parce que des services maison, comme celui d'Alice, tournent rarement sur un port standard.

Résultat attendu :

47521/tcp open  unknown

---

### 3.5 Tentative d'identification du service

```
sudo nmap -sV -sC -p 47521 192.168.50.10
```
![Pasted image 20261227204922.png](../screenshots/Pasted%20image%2020261227204922.png)
**Logique métier** : nmap essaie de deviner _quel logiciel_ tourne derrière ce port en lui envoyant des sondes connues (HTTP, SSH, FTP, etc.) et en lisant une éventuelle bannière. Ici le service ne répondra à aucune sonde standard (`unknown`) — **c'est un résultat réaliste et important** : un protocole "maison" comme celui du zip échappe à la reconnaissance automatique. Ça justifie pourquoi un attaquant doit passer à l'observation manuelle du trafic (Wireshark, étape 4) plutôt que de se fier uniquement à l'outillage automatisé.

---

### 3.6 Sondage manuel du port (optionnel mais instructif)

```
echo "GET" | nc -w 2 192.168.50.10 47521 | xxd | head -5
```
![Pasted image 20261227205026.png](../screenshots/Pasted%20image%2020261227205026.png)
**Logique métier** : j'ajoute `xxd` pour voir les octets bruts même si ce n'est pas du texte lisible — ça confirme la réception d'une réponse (`iv:ciphertext` en hex ASCII, donc lisible normalement) sans dépendre du terminal pour l'affichage. Tu dois voir quelque chose comme `3437 3835 3138...` (les caractères hexadécimaux de la réponse).

---

---

### Ce qu'on retient pour la suite

|Information obtenue|Comment|
|---|---|
|IP d'Alice|`192.168.50.10` (nmap `-sn`)|
|Port ouvert|`47521` (nmap `-p-`)|
|Nature du service|Protocole texte maison, non identifiable par signature|
|Format des données|`iv_hex:ciphertext_hex` (sondage manuel)|
