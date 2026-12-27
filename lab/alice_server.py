"""
VM-ALICE (Windows 10) -- detient la cle secrete, chiffre le message, et
l'expose sur le reseau. Utilise server/tcp_server.py du zip tel quel
(ce fichier n'en modifie aucune ligne : il se contente de l'importer
et de le demarrer avec des parametres).

Place ce fichier dans : padding_oracle_cbc/padding_oracle_cbc/alice_server.py
(cote a cote avec les dossiers server/, client/, common/)

Lancer :  python alice_server.py
Necessite :  pip install cryptography (seule des 3 VM a en avoir besoin)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from server.tcp_server import PaddingOracleTCPServer

HOST = "0.0.0.0"
PORT = 47521
SECRET_MESSAGE = b"Alice a Bob : RDV demain 15h au point convenu, code 7342."


def main():
    srv = PaddingOracleTCPServer(
        mode="vulnerable",
        host=HOST,
        port=PORT,
        demo_message=SECRET_MESSAGE,
    )
    srv.start()
    print(f"[ALICE] Serveur vulnerable demarre sur {HOST}:{PORT}")
    print(f"[ALICE] (prive) message secret = {SECRET_MESSAGE!r}")
    print("[ALICE] En attente de connexions... Ctrl+C pour arreter.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[ALICE] Arret du serveur.")
        srv.stop()


if __name__ == "__main__":
    main()
