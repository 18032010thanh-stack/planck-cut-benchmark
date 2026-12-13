"""X25519 exchange with authenticated encryption for offline QA only."""
import os,sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey,X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.hashes import SHA256
mode=sys.argv[1]
if mode=='generate':
    priv=X25519PrivateKey.generate()
    Path(sys.argv[2]).write_bytes(priv.private_bytes_raw());Path(sys.argv[3]).write_bytes(priv.public_key().public_bytes_raw())
else:
    a,b,src,dst=map(Path,sys.argv[2:6])
    shared=X25519PrivateKey.from_private_bytes(a.read_bytes()).exchange(X25519PublicKey.from_public_bytes(b.read_bytes()))
    aes=AESGCM(HKDF(algorithm=SHA256(),length=32,salt=None,info=b'Astra review').derive(shared))
    data=src.read_bytes()
    if mode=='seal':
        nonce=os.urandom(12);dst.write_bytes(nonce+aes.encrypt(nonce,data,None))
    else:dst.write_bytes(aes.decrypt(data[:12],data[12:],None))
