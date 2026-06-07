import socket
import json
import time
import random

LEADER_HOST = "node5"
LEADER_PORT = 5005


def send_transaction(tx):

    try:

        s = socket.socket()

        s.connect((LEADER_HOST, LEADER_PORT))

        s.send(json.dumps({
            "type": "transaction",
            "tx": tx
        }).encode())

        s.close()

    except Exception as e:

        print("Send failed:", e)


if __name__ == "__main__":

    counter = 1

    while True:

        tx = {
            "txid": f"TX_{counter}",
            "sender": f"user_{random.randint(1,10)}",
            "receiver": f"user_{random.randint(11,20)}",
            "amount": random.randint(1,1000)
        }

        send_transaction(tx)

        print("Submitted", tx)

        counter += 1

        time.sleep(2)