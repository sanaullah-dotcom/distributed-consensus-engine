import random
import time
from node import Node


class Adversary(Node):

    def __init__(self, node_id):
        super().__init__(node_id)

        print(f"[ADVERSARY] Node {node_id} started")

    #################################################
    # MALICIOUS PAXOS
    #################################################

    def paxos_propose(self, transaction):

        proposal = int(time.time())

        self.broadcast({
            "type": "prepare",
            "proposal": proposal
        })

        time.sleep(1)

        fake_tx = {
            "sender": "attacker",
            "amount": 999999
        }

        self.broadcast({
            "type": "accept",
            "proposal": proposal,
            "value": fake_tx
        })

        print("[ADVERSARY] Sent fake Paxos value")

    #################################################
    # MALICIOUS PBFT
    #################################################

    def pbft_pre_prepare(self, transaction):

        nodes = list(range(1, 6))

        if len(nodes) < 2:
            return

        tx_a = {
            "txid": "A",
            "amount": 100
        }

        tx_b = {
            "txid": "B",
            "amount": 1000000
        }

        half = len(nodes) // 2

        first_group = nodes[:half]
        second_group = nodes[half:]

        for node in first_group:

            if node != self.node_id:

                self.send(node, {
                    "type": "pre_prepare",
                    "tx": tx_a
                })

        for node in second_group:

            if node != self.node_id:

                self.send(node, {
                    "type": "pre_prepare",
                    "tx": tx_b
                })

        print(
            "[ADVERSARY] Equivocation attack executed"
        )

    #################################################
    # MESSAGE DROPPING
    #################################################

    def send(self, target_id, message):

        if random.random() < 0.30:

            print(
                f"[ADVERSARY] Dropped message to {target_id}"
            )

            return

        super().send(target_id, message)

    #################################################
    # REPLAY ATTACK
    #################################################

    def replay_attack(self):

        fake_prepare = {
            "type": "prepare_pbft",
            "tx": {
                "txid": "OLD_TX",
                "amount": 500
            }
        }

        while True:

            time.sleep(15)

            self.broadcast(fake_prepare)

            print(
                "[ADVERSARY] Replayed old PBFT message"
            )


if __name__ == "__main__":

    import os
    import threading

    node_id = int(os.environ["NODE_ID"])

    adv = Adversary(node_id)

    threading.Thread(
        target=adv.replay_attack,
        daemon=True
    ).start()
    adv.leader_id = 5
    adv.start()