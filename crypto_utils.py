import hashlib
import json
import time
import uuid
from typing import Dict, Any, Tuple, Optional
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64

class CryptoUtils:
    """
    Cryptographic utilities for the voting system.
    
    Provides:
    - SHA-256 hashing for blocks and votes
    - Digital signatures for secure vote casting
    - Public/private key generation and management
    - Vote encryption and verification
    """
    
    @staticmethod
    def sha256_hash(data: str) -> str:
        """
        Generate SHA-256 hash of data.
        
        Args:
            data: String data to hash
            
        Returns:
            Hexadecimal hash string
        """
        return hashlib.sha256(data.encode()).hexdigest()
    
    @staticmethod
    def hash_vote(vote_data: Dict[str, Any]) -> str:
        """
        Hash a vote data dictionary.
        
        Args:
            vote_data: Vote dictionary to hash
            
        Returns:
            Hash of the vote data
        """
        vote_str = json.dumps(vote_data, sort_keys=True)
        return CryptoUtils.sha256_hash(vote_str)
    
    @staticmethod
    def hash_block(block_data: Dict[str, Any]) -> str:
        """
        Hash a block data dictionary.
        
        Args:
            block_data: Block dictionary to hash
            
        Returns:
            Hash of the block data
        """
        block_str = json.dumps(block_data, sort_keys=True)
        return CryptoUtils.sha256_hash(block_str)

class KeyPair:
    """
    Represents a public/private key pair for digital signatures.
    
    In a real voting system, each voter would have their own key pair
    for signing their votes securely.
    """
    
    def __init__(self, key_size: int = 2048):
        """
        Generate a new RSA key pair.
        
        Args:
            key_size: Size of the RSA key in bits
        """
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=key_size,
            backend=default_backend()
        )
        self.public_key = self.private_key.public_key()
        self.key_id = str(uuid.uuid4())
    
    def sign_data(self, data: str) -> str:
        """
        Sign data with the private key.
        
        Args:
            data: String data to sign
            
        Returns:
            Base64 encoded signature
        """
        signature = self.private_key.sign(
            data.encode(),
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        return base64.b64encode(signature).decode()
    
    def verify_signature(self, data: str, signature: str) -> bool:
        """
        Verify a signature using the public key.
        
        Args:
            data: Original data that was signed
            signature: Base64 encoded signature to verify
            
        Returns:
            True if signature is valid, False otherwise
        """
        try:
            signature_bytes = base64.b64decode(signature.encode())
            self.public_key.verify(
                signature_bytes,
                data.encode(),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            return True
        except Exception:
            return False
    
    def get_public_key_pem(self) -> str:
        """Get the public key in PEM format."""
        pem = self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        return pem.decode()
    
    def get_private_key_pem(self) -> str:
        """Get the private key in PEM format."""
        pem = self.private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        return pem.decode()

class VoteSignature:
    """
    Handles digital signatures for votes.
    
    This ensures that:
    1. Only authorized voters can cast votes
    2. Votes cannot be tampered with
    3. Vote authenticity can be verified
    """
    
    def __init__(self, voter_id: str):
        """
        Initialize with a voter ID and generate key pair.
        
        Args:
            voter_id: Unique identifier for the voter
        """
        self.voter_id = voter_id
        self.key_pair = KeyPair()
    
    def sign_vote(self, vote_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sign a vote with the voter's private key.
        
        Args:
            vote_data: Vote data to sign
            
        Returns:
            Vote data with signature and public key
        """
        # Add voter ID and timestamp to vote data
        signed_vote = vote_data.copy()
        signed_vote['voter_id'] = self.voter_id
        signed_vote['timestamp'] = time.time()
        signed_vote['key_id'] = self.key_pair.key_id
        
        # Create vote string for signing
        vote_str = json.dumps(signed_vote, sort_keys=True)
        
        # Sign the vote
        signature = self.key_pair.sign_data(vote_str)
        signed_vote['signature'] = signature
        signed_vote['public_key'] = self.key_pair.get_public_key_pem()
        
        return signed_vote
    
    def verify_vote_signature(self, signed_vote: Dict[str, Any]) -> bool:
        """
        Verify the signature of a signed vote.
        
        Args:
            signed_vote: Vote data with signature
            
        Returns:
            True if signature is valid, False otherwise
        """
        try:
            # Extract signature and public key
            signature = signed_vote.pop('signature', None)
            public_key_pem = signed_vote.pop('public_key', None)
            
            if not signature or not public_key_pem:
                return False
            
            # Recreate vote string for verification
            vote_str = json.dumps(signed_vote, sort_keys=True)
            
            # Load public key and verify
            public_key = serialization.load_pem_public_key(
                public_key_pem.encode(),
                backend=default_backend()
            )
            
            signature_bytes = base64.b64decode(signature.encode())
            public_key.verify(
                signature_bytes,
                vote_str.encode(),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            
            return True
            
        except Exception as e:
            print(f"Signature verification failed: {e}")
            return False

class VoteEncryption:
    """
    Handles vote encryption for privacy.
    
    In a real system, votes might be encrypted to maintain voter privacy
    while still allowing verification of vote authenticity.
    """
    
    @staticmethod
    def encrypt_vote_data(vote_data: Dict[str, Any], public_key_pem: str) -> str:
        """
        Encrypt vote data with a public key.
        
        Args:
            vote_data: Vote data to encrypt
            public_key_pem: Public key in PEM format
            
        Returns:
            Base64 encoded encrypted data
        """
        try:
            public_key = serialization.load_pem_public_key(
                public_key_pem.encode(),
                backend=default_backend()
            )
            
            vote_str = json.dumps(vote_data, sort_keys=True)
            encrypted_data = public_key.encrypt(
                vote_str.encode(),
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None
                )
            )
            
            return base64.b64encode(encrypted_data).decode()
            
        except Exception as e:
            print(f"Encryption failed: {e}")
            return ""
    
    @staticmethod
    def decrypt_vote_data(encrypted_data: str, private_key_pem: str) -> Optional[Dict[str, Any]]:
        """
        Decrypt vote data with a private key.
        
        Args:
            encrypted_data: Base64 encoded encrypted data
            private_key_pem: Private key in PEM format
            
        Returns:
            Decrypted vote data or None if decryption fails
        """
        try:
            private_key = serialization.load_pem_private_key(
                private_key_pem.encode(),
                password=None,
                backend=default_backend()
            )
            
            encrypted_bytes = base64.b64decode(encrypted_data.encode())
            decrypted_data = private_key.decrypt(
                encrypted_bytes,
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None
                )
            )
            
            return json.loads(decrypted_data.decode())
            
        except Exception as e:
            print(f"Decryption failed: {e}")
            return None

# Example usage and testing
if __name__ == "__main__":
    # Test hashing
    test_data = "Hello, Blockchain!"
    hash_result = CryptoUtils.sha256_hash(test_data)
    print(f"SHA-256 hash of '{test_data}': {hash_result}")
    
    # Test vote hashing
    test_vote = {"voter_id": "user1", "candidate": "Alice", "timestamp": time.time()}
    vote_hash = CryptoUtils.hash_vote(test_vote)
    print(f"Vote hash: {vote_hash}")
    
    # Test digital signatures
    voter = VoteSignature("user1")
    signed_vote = voter.sign_vote(test_vote)
    print(f"Signed vote: {signed_vote}")
    
    # Verify signature
    is_valid = voter.verify_vote_signature(signed_vote.copy())
    print(f"Signature verification: {'SUCCESS' if is_valid else 'FAILED'}")
    
    # Test with tampered vote
    tampered_vote = signed_vote.copy()
    tampered_vote['candidate'] = 'Bob'  # Change the candidate
    is_valid_tampered = voter.verify_vote_signature(tampered_vote)
    print(f"Tampered vote verification: {'SUCCESS' if is_valid_tampered else 'FAILED'}")
    
    # Test encryption (simplified)
    print("\nCryptographic utilities ready for use!") 