#!/usr/bin/env python3
"""
Test script for Blockchain Voting System
Tests all major components to ensure they work correctly.
"""

import sys
import time
from blockchain import Blockchain
from merkle_tree import VoteMerkleTree
from crypto_utils import VoteSignature, CryptoUtils
from database import Database

def test_blockchain():
    """Test blockchain functionality."""
    print("🧪 Testing Blockchain...")
    
    # Create blockchain
    blockchain = Blockchain(difficulty=2)  # Lower difficulty for faster testing
    
    # Test initial state
    assert len(blockchain.chain) == 1, "Genesis block should be created"
    assert blockchain.chain[0].index == 0, "Genesis block should have index 0"
    
    # Test adding votes
    test_votes = [
        {"voter_id": "test1", "candidate": "Alice", "timestamp": time.time()},
        {"voter_id": "test2", "candidate": "Bob", "timestamp": time.time()},
        {"voter_id": "test3", "candidate": "Alice", "timestamp": time.time()}
    ]
    
    for vote in test_votes:
        blockchain.add_vote(vote)
    
    # Test mining
    if blockchain.pending_votes:
        block = blockchain.mine_pending_votes()
        assert block is not None, "Block should be mined"
        assert block.index > 0, "Mined block should have index > 0"
    
    # Test chain validation
    assert blockchain.is_chain_valid(), "Blockchain should be valid"
    
    print("✅ Blockchain tests passed!")

def test_merkle_tree():
    """Test Merkle tree functionality."""
    print("🧪 Testing Merkle Tree...")
    
    # Create test votes
    test_votes = [
        {"voter_id": "user1", "candidate": "Alice", "timestamp": time.time()},
        {"voter_id": "user2", "candidate": "Bob", "timestamp": time.time()},
        {"voter_id": "user3", "candidate": "Alice", "timestamp": time.time()},
        {"voter_id": "user4", "candidate": "Charlie", "timestamp": time.time()}
    ]
    
    # Create Merkle tree
    vote_tree = VoteMerkleTree(test_votes)
    
    # Test root hash
    root_hash = vote_tree.get_root_hash()
    assert root_hash != "", "Root hash should not be empty"
    
    # Test proof generation and verification
    test_vote = test_votes[1]  # Second vote
    proof = vote_tree.get_vote_proof(1)
    
    # Verify the proof
    is_valid = vote_tree.verify_vote(test_vote, proof)
    assert is_valid, "Merkle proof verification should succeed"
    
    # Test with invalid vote
    invalid_vote = {"voter_id": "fake", "candidate": "Fake", "timestamp": time.time()}
    is_invalid = vote_tree.verify_vote(invalid_vote, proof)
    assert not is_invalid, "Invalid vote should fail verification"
    
    print("✅ Merkle Tree tests passed!")

def test_cryptography():
    """Test cryptographic functionality."""
    print("🧪 Testing Cryptography...")
    
    # Test hashing
    test_data = "Hello, Blockchain!"
    hash_result = CryptoUtils.sha256_hash(test_data)
    assert len(hash_result) == 64, "SHA-256 hash should be 64 characters"
    
    # Test vote hashing
    test_vote = {"voter_id": "user1", "candidate": "Alice", "timestamp": time.time()}
    vote_hash = CryptoUtils.hash_vote(test_vote)
    assert len(vote_hash) == 64, "Vote hash should be 64 characters"
    
    # Test digital signatures
    voter = VoteSignature("user1")
    signed_vote = voter.sign_vote(test_vote)
    
    # Verify signature
    is_valid = voter.verify_vote_signature(signed_vote.copy())
    assert is_valid, "Digital signature verification should succeed"
    
    # Test with tampered vote
    tampered_vote = signed_vote.copy()
    tampered_vote['candidate'] = 'Bob'
    is_tampered = voter.verify_vote_signature(tampered_vote)
    assert not is_tampered, "Tampered vote should fail verification"
    
    print("✅ Cryptography tests passed!")

def test_database():
    """Test database functionality."""
    print("🧪 Testing Database...")
    
    # Create database
    db = Database("test_voting_system.db")
    
    # Test user operations
    user_added = db.add_user("test_user", "Test User", "test@example.com")
    assert user_added, "User should be added successfully"
    
    user = db.get_user("test_user")
    assert user is not None, "User should be retrieved"
    assert user['username'] == "Test User", "Username should match"
    
    # Test vote operations
    vote_data = {
        'voter_id': 'test_user',
        'candidate': 'Alice',
        'vote_hash': 'test_hash_123',
        'signature': 'test_signature',
        'public_key': 'test_key',
        'block_index': 1,
        'timestamp': time.time()
    }
    
    vote_added = db.add_vote(vote_data)
    assert vote_added, "Vote should be added successfully"
    
    vote = db.get_vote('test_hash_123')
    assert vote is not None, "Vote should be retrieved"
    assert vote['candidate'] == 'Alice', "Candidate should match"
    
    # Test statistics
    stats = db.get_vote_statistics()
    assert stats['total_users'] >= 1, "Should have at least one user"
    assert stats['total_votes'] >= 1, "Should have at least one vote"
    
    print("✅ Database tests passed!")

def test_integration():
    """Test integration between components."""
    print("🧪 Testing Integration...")
    
    # Create components
    blockchain = Blockchain(difficulty=2)
    db = Database("test_integration.db")
    
    # Create voter and sign vote
    voter = VoteSignature("integration_user")
    vote_data = {"candidate": "Alice", "timestamp": time.time()}
    signed_vote = voter.sign_vote(vote_data)
    vote_hash = CryptoUtils.hash_vote(signed_vote)
    signed_vote['vote_hash'] = vote_hash
    
    # Add to blockchain and database
    blockchain.add_vote(signed_vote)
    db.add_vote(signed_vote)
    
    # Mine block
    if blockchain.pending_votes:
        block = blockchain.mine_pending_votes()
        db.add_block(block.__dict__)
    
    # Verify integration
    assert len(blockchain.chain) > 1, "Blockchain should have mined blocks"
    assert db.get_vote(vote_hash) is not None, "Vote should be in database"
    
    print("✅ Integration tests passed!")

def main():
    """Run all tests."""
    print("🚀 Starting Blockchain Voting System Tests...\n")
    
    try:
        test_blockchain()
        test_merkle_tree()
        test_cryptography()
        test_database()
        test_integration()
        
        print("\n🎉 All tests passed! The system is working correctly.")
        print("\n📋 System Components Verified:")
        print("   ✅ Blockchain with Proof-of-Work")
        print("   ✅ Merkle Tree for vote verification")
        print("   ✅ Cryptographic signatures and hashing")
        print("   ✅ Database operations")
        print("   ✅ Component integration")
        
        print("\n🌐 You can now run the web application with:")
        print("   source venv/bin/activate && python app.py")
        print("   Then visit: http://localhost:5000")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 