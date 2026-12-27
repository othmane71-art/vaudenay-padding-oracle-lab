"""
VM-BOB (Windows 10) -- destinataire legitime : se connecte a Alice et
recupere le message chiffre (IV + ciphertext). C'est cet echange que
l'attaquant intercepte avec Wireshark.

Place ce fichier dans : padding_oracle_cbc/padding_oracle_cbc/bob_fetch.py

Lancer :  python bob_fetch.py
Necessite : rien a installer (aucune lib crypto cote client).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from client.tcp_oracle import TCPOracleClient

ALICE_IP = "192.168.50.10"
PORT = 47521


def main():
    print(f"[BOB] Connexion a Alice ({ALICE_IP}:{PORT})...")
    client = TCPOracleClient(ALICE_IP, PORT, mode="vulnerable")
    iv, ct = client.get_demo_ciphertext()
    print("[BOB] Message chiffre recu d'Alice :")
    print(f"      IV         = {iv.hex()}")
    print(f"      Ciphertext = {ct.hex()}")
    print("[BOB] Je ne peux pas lire le contenu sans la cle (normal).")
    client.close()


if __name__ == "__main__":
    main()
