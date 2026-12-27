
### Étape 6 — Vérification et bilan (clôture du lab)

#### 6.1 Vérification croisée

Compare toi-même la ligne `SECRET_MESSAGE` dans `alice_server.py` (sur Alice) avec le résultat affiché par Kali — identiques caractère pour caractère, y compris la ponctuation et les chiffres.
![Pasted image 20261227211527.png](../screenshots/Pasted%20image%2020261227211527.png)
#### 6.2 Récapitulatif de la chaîne d'attaque réalisée

|Phase|Outil|Ce qui a été appris/obtenu|
|---|---|---|
|Recon passive|`nmap -sn`|Les hôtes vivants du réseau|
|Recon active|`nmap -p-`, `-sV -sC`, `nc`|Le port (47521), le format du protocole|
|Interception|Wireshark|IV + ciphertext réel échangé Alice→Bob|
|Exploitation|`attacker_attack.py` (= client/attack.py du zip)|Le message clair, sans la clé|

#### 6.3 Points à retenir 

- **16 384 requêtes en quelques secondes vers le même port** = signature très reconnaissable pour un IDS/EDR ou un simple rate-limiting — contrairement aux 2 phases précédentes (recon, interception), qui sont plus discrètes.
- Le protocole est en clair sur le fil : un vrai TLS aurait bloqué l'étape Wireshark (tu n'aurais vu que du binaire chiffré illisible dans le "Follow TCP Stream").
- La contre-mesure du zip (server/secure_server.py, mode `etm` = encrypt-then-MAC) rendrait cette attaque impossible : le MAC est vérifié avant tout déchiffrement, donc le padding n'est jamais testé.
