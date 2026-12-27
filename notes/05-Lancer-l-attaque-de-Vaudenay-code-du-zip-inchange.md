
## Étape 5 — Lancer l'attaque de Vaudenay 

### 5.1 Renseigner les valeurs interceptées dans le script

Sur Kali :

```
nano ~/lab/padding_oracle_cbc/padding_oracle_cbc/attacker_attack.py
```

Modifie ces 3 lignes :

```
PORT = 47521

IV_HEX = "de2fe39e113bb66e2cba7ae49e9c36d5"
CT_HEX = "3e55d4ca548d16ce186035011da2c080179dc219e77bdf1c651f3b9b197dc2fee3132f539a8024bedaa92270768b0a19092a07a42f9fec4ae291e2a29bb49b3b"
```
![Pasted image 20261227210657.png](../screenshots/Pasted%20image%2020261227210657.png)
Sauvegarde (`Ctrl+O`, Entrée, `Ctrl+X` dans nano).

**Logique métier** : jusqu'ici, Kali n'a fait que de l'écoute (passif) et de la reconnaissance (actif mais limité à "quel protocole/port"). Cette étape est différente : **abuser activement** du serveur d'Alice en lui posant des milliers de questions ciblées — c'est le cœur de l'attaque de Vaudenay, implémentée dans client/attack.py sans aucune modification.

### 5.2 Lancer l'attaque

```
cd ~/lab/padding_oracle_cbc/padding_oracle_cbc
python3 attacker_attack.py
```
![Pasted image 20261227210826.png](../screenshots/Pasted%20image%2020261227210826.png)
**Logique métier** : le script va se connecter directement au port 47521 d'Alice et tester jusqu'à 256 valeurs par octet (requêtes `iv falsifié : ciphertext` → réponse "padding valide / invalide"), en reconstruisant le bloc intermédiaire `D_K(C_i)` puis le texte clair, **sans jamais connaître la clé AES**. Le message fait ~60 octets (4 blocs) → attends-toi à environ 4×16×256 ≈ 16 000 requêtes, donc quelques dizaines de secondes.

Pendant ce temps, si tu veux, regarde la console d'Alice : tu verras une rafale de connexions TCP rapprochées — **ça, contrairement à l'étape 4, c'est détectable** (différence clé entre interception passive et exploitation active).

---

## ==🟢🎯 Attaque réussie==

==🟢Message recupere SANS la cle : b'Alice a Bob : RDV demain 15h au point convenu, code 7342.'==
==🟢Requetes envoyees a l'oracle   : 16384==

==🟢C'est **exactement** le message secret défini dans `alice_server.py` (`SECRET_MESSAGE`). Kali a reconstruit le texte clair complet sans jamais avoir connu la clé AES — uniquement en exploitant la réponse binaire "padding valide / invalide" du serveur, 256 requêtes par octet × 64 octets = 16 384 requêtes (4 blocs de 16 octets).==

