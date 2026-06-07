import os
import json
import base64

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization

from cryptography.hazmat.primitives.asymmetric import (
    rsa,
    padding
)

KEY_DIR = "keys"


def create_key_directory():

    os.makedirs(KEY_DIR, exist_ok=True)


def generate_keys(node_id):

    create_key_directory()

    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )

    public_key = private_key.public_key()

    with open(
        f"{KEY_DIR}/private_{node_id}.pem",
        "wb"
    ) as f:

        f.write(
            private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            )
        )

    with open(
        f"{KEY_DIR}/public_{node_id}.pem",
        "wb"
    ) as f:

        f.write(
            public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
        )

    return private_key, public_key


def load_private_key(node_id):

    path = f"{KEY_DIR}/private_{node_id}.pem"

    if not os.path.exists(path):
        generate_keys(node_id)

    with open(path, "rb") as f:

        return serialization.load_pem_private_key(
            f.read(),
            password=None
        )


def load_public_key(node_id):

    path = f"{KEY_DIR}/public_{node_id}.pem"

    if not os.path.exists(path):
        generate_keys(node_id)

    with open(path, "rb") as f:

        return serialization.load_pem_public_key(
            f.read()
        )


def sign_message(private_key, message):

    payload = json.dumps(
        message,
        sort_keys=True
    ).encode()

    signature = private_key.sign(
        payload,
        padding.PSS(
            mgf=padding.MGF1(
                hashes.SHA256()
            ),
            salt_length=padding.PSS.MAX_LENGTH
        ),
        hashes.SHA256()
    )

    return base64.b64encode(
        signature
    ).decode()


def verify_signature(
        public_key,
        message,
        signature
):

    try:

        payload = json.dumps(
            message,
            sort_keys=True
        ).encode()

        public_key.verify(
            base64.b64decode(signature),
            payload,
            padding.PSS(
                mgf=padding.MGF1(
                    hashes.SHA256()
                ),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )

        return True

    except Exception:

        return False