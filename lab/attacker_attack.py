"""
VM-KALI (attaquant) -- derniere etape, APRES :
  1) la reconnaissance nmap (trouver PORT),
  2) la capture Wireshark (trouver IV_HEX et CT_HEX).

Utilise uniquement du code du zip : client/attack.py (l'attaque de
Vaudenay) et client/tcp_oracle.py (le client reseau). Aucune lib crypto
necessaire ici, exactement comme un vrai attaquant qui n'a jamais la cle.

Place ce fichier dans : padding_oracle_cbc/padding_oracle_cbc/attacker_attack.py

Lancer :  python3 attacker_attack.py

Valeurs ci-dessous = celles effectivement interceptees lors de
l'execution documentee dans ce depot (voir README.md / notes/).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from client.tcp_oracle import TCPOracleClient
from client.attack import decrypt_message

ALICE_IP = "192.168.50.10"
PORT = 47521

IV_HEX = "de2fe39e113bb66e2cba7ae49e9c36d5"
CT_HEX = ("3e55d4ca548d16ce186035011da2c080179dc219e77bdf1c651f3b9b197dc2"
          "fee3132f539a8024bedaa92270768b0a19092a07a42f9fec4ae291e2a29bb49b3b")


def main():
    iv = bytes.fromhex(IV_HEX)
    ct = bytes.fromhex(CT_HEX)

    print(f"[ATTAQUANT] Connexion a l'oracle d'Alice ({ALICE_IP}:{PORT})...")
    client = TCPOracleClient(ALICE_IP, PORT, mode="vulnerable")
    oracle = client.oracle_fn()

    print("[ATTAQUANT] Lancement de l'attaque de Vaudenay...")
    recovered, stats = decrypt_message(oracle, iv, ct)

    print()
    print("================ RESULTAT ================")
    print(f"Message recupere SANS la cle : {recovered!r}")
    print(f"Requetes envoyees a l'oracle   : {stats['queries']}")
    print("============================================")

    client.close()


if __name__ == "__main__":
    main()
