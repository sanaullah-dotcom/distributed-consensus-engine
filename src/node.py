import socket
import threading
import json
import time
import os

from crypto_utils import (
    load_private_key,
    load_public_key,
    sign_message,
    verify_signature
)

HOST = "0.0.0.0"

ALL_NODES = {
    1: ("node1", 5001),
    2: ("node2", 5002),
    3: ("node3", 5003),
    4: ("node4", 5004),
    5: ("node5", 5005),
    6: ("adversary", 5006)
}

class Node:

    def __init__(self, node_id):

        self.node_id = node_id
        self.host, self.port = ALL_NODES[node_id]

    
        self.leader_id = 5

        self.last_heartbeat = time.time()

        self.highest_prepare = 0

        self.accepted_value = None

        self.promises = 0
        self.accepted_count = 0

        self.mode = "PAXOS"

        self.transaction_log = []

        self.private_key = load_private_key(
            self.node_id
        )
        os.makedirs("logs", exist_ok=True)
        os.makedirs("keys", exist_ok=True)
        os.makedirs("data", exist_ok=True)

    #########################################################
    # NETWORK
    #########################################################

    def send(self, target_id, message):

        try:

            host, port = ALL_NODES[target_id]

            s = socket.socket()

            s.connect((host, port))

            s.send(json.dumps(message).encode())

            s.close()

        except Exception:
            pass

    def broadcast(self, message):

        CONSENSUS_NODES = [1,2,3,4,5]
        for node_id in CONSENSUS_NODES:

            if node_id != self.node_id:

                self.send(node_id, message)

    #########################################################
    # SERVER
    #########################################################

    def start_server(self):

        server = socket.socket()

        server.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1
        )
        server.bind((HOST, self.port))
        server.listen()

        print(f"Node {self.node_id} listening {self.port}")

        while True:

            conn, _ = server.accept()

            data = conn.recv(65535)

            if data:

                threading.Thread(
                    target=self.handle_message,
                    args=(json.loads(data.decode()),)
                ).start()

    #########################################################
    # HEARTBEAT
    #########################################################

    def heartbeat_loop(self):

        while True:

            if self.node_id == self.leader_id:

                self.broadcast({
                    "type": "heartbeat",
                    "leader": self.node_id
                })

            time.sleep(2)

    #########################################################
    # FAILURE DETECTION
    #########################################################

    def election_monitor(self):
        if self.node_id == 6:
            return
        while True:

            if self.node_id != self.leader_id:

                if time.time() - self.last_heartbeat > 5:

                    print(
                        f"Node {self.node_id} starting election"
                    )

                    self.start_election()

            time.sleep(2)

    #########################################################
    # BULLY ELECTION
    #########################################################

    def start_election(self):
        if self.node_id == 6:
            return
        
        higher_nodes = [
            n for n in [1,2,3,4,5]
            if n > self.node_id
        ]
        

        alive = False

        for node in higher_nodes:

            try:

                self.send(node, {
                    "type": "election",
                    "candidate": self.node_id
                })

                alive = True

            except:
                pass

        if not alive:

            self.become_leader()

    def become_leader(self):
        if self.node_id == 6:
            return
        self.leader_id = self.node_id

        print(f"Node {self.node_id} elected leader")

        self.broadcast({
            "type": "coordinator",
            "leader": self.node_id
        })

    #########################################################
    # PAXOS
    #########################################################

    def paxos_propose(self, transaction):

        proposal = int(time.time())

        self.promises = 1

        self.broadcast({
            "type": "prepare",
            "proposal": proposal
        })

        time.sleep(2)

        if self.promises >= 3:

            self.accepted_count = 1

            self.broadcast({
                "type": "accept",
                "proposal": proposal,
                "value": transaction
            })

    #########################################################
    # PBFT
    #########################################################

    def pbft_pre_prepare(self, transaction):

        signature = sign_message(
            self.private_key,
            transaction
        )
        self.broadcast({
            "type": "pre_prepare",
            "tx": transaction,
            "sender": self.node_id,
            "signature": signature  
        })

    #########################################################
    # LOGGING
    #########################################################
    
    def log_transaction(self, tx):

        # Add transaction to memory
        self.transaction_log.append(tx)

        # Create folders if not present
        os.makedirs("logs", exist_ok=True)
        os.makedirs("data", exist_ok=True)

    # Append transaction log
        with open(
            f"logs/node_{self.node_id}.log",
            "a"
        ) as f:

            f.write(
                json.dumps(tx) + "\n"
            )

    # Save complete ledger state
        with open(
            f"data/ledger_{self.node_id}.json",
            "w"
        ) as f:

            json.dump(
                self.transaction_log,
                f,
                indent=4
         )

        print(
            f"[{time.strftime('%H:%M:%S')}] "
            f"Node {self.node_id} committed {tx}"
            )

    #########################################################
    # MESSAGE HANDLER
    #########################################################

    def handle_message(self, msg):

        msg_type = msg.get("type")

        #################################################
        # HEARTBEAT
        #################################################

        if msg_type == "heartbeat":

            self.last_heartbeat = time.time()

            self.leader_id = msg["leader"]

        #################################################
        # ELECTION
        #################################################

        elif msg_type == "election":

            if self.node_id > msg["candidate"]:

                self.send(
                    msg["candidate"],
                    {
                        "type": "ok"
                    }
                )

                self.start_election()

        elif msg_type == "coordinator":

            self.leader_id = msg["leader"]

        #################################################
        # PAXOS
        #################################################

        elif msg_type == "prepare":

            proposal = msg["proposal"]

            if proposal > self.highest_prepare:

                self.highest_prepare = proposal

                self.send(
                    self.leader_id,
                    {
                        "type": "promise"
                    }
                )

        elif msg_type == "promise":

            self.promises += 1

        elif msg_type == "accept":

            self.accepted_value = msg["value"]

            self.send(
                self.leader_id,
                {
                    "type": "accepted"
                }
            )


        elif msg_type == "accepted":

            self.accepted_count += 1

            if (
                self.accepted_count >= 3
                and self.accepted_value is not None
                ):

                self.broadcast({
                    "type": "commit",
                    "tx": self.accepted_value
                })

      
        elif msg_type == "commit":

            if msg["tx"] is not None:

                self.log_transaction(
                msg["tx"]
            )

        #################################################
        # PBFT
        #################################################

    
        elif msg_type == "pre_prepare":

            sender = msg["sender"]

            public_key = load_public_key(
                sender
            )

            valid = verify_signature(
                public_key,
                msg["tx"],
                msg["signature"]
            )

            if not valid:

                print(
                    f"PBFT: Invalid signature "
                    f"from node {sender}"
                )

                with open(
                    "logs/byzantine.log",
                    "a"
                ) as f:

                    f.write(
                        f"Rejected node "
                        f"{sender} invalid signature\n"
                    )

                return

            self.broadcast({
                "type": "prepare_pbft",
                "tx": msg["tx"]
            })

        elif msg_type == "prepare_pbft":

            self.broadcast({
                "type": "commit_pbft",
                "tx": msg["tx"]
            })

        elif msg_type == "commit_pbft":

            self.log_transaction(
                msg["tx"]
            )

        #################################################
        # CLIENT REQUEST
        #################################################

        elif msg_type == "transaction":

            tx = msg["tx"]

            if self.mode == "PAXOS":

                if self.node_id == self.leader_id:

                    self.paxos_propose(tx)

            else:

                if self.node_id == self.leader_id:

                    self.pbft_pre_prepare(tx)

    #########################################################
    # START
    #########################################################

    def start(self):

        threading.Thread(
            target=self.start_server,
            daemon=True
        ).start()

        threading.Thread(
            target=self.heartbeat_loop,
            daemon=True
        ).start()

        threading.Thread(
            target=self.election_monitor,
            daemon=True
        ).start()

        while True:
            time.sleep(1)


if __name__ == "__main__":
    node_id = int(os.environ["NODE_ID"])

    node = Node(node_id)

    print(f"Node {node_id} started")

    node.start()