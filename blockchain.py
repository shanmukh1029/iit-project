import hashlib
import json
import time
from typing import List, Dict, Any
from dataclasses import dataclass, asdict

@dataclass
class Block:
    """
    Represents a block in the blockchain.
    
    Attributes:
        index: Position of the block in the chain
        timestamp: When the block was created
        data: The actual data (votes in our case)
        previous_hash: Hash of the previous block
        hash: Hash of the current block
        nonce: Number used in Proof-of-Work
    """
    index: int
    timestamp: float
    data: List[Dict[str, Any]]
    previous_hash: str
    hash: str = ""
    nonce: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert block to dictionary for hashing."""
        return {
            'index': self.index,
            'timestamp': self.timestamp,
            'data': self.data,
            'previous_hash': self.previous_hash,
            'nonce': self.nonce
        }
    
    def calculate_hash(self) -> str:
        """Calculate SHA-256 hash of the block."""
        block_string = json.dumps(self.to_dict(), sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()

class Blockchain:
    """
    Main blockchain class that manages the chain of blocks.
    
    This implements:
    - Block creation and mining
    - Proof-of-Work consensus
    - Chain validation
    - Block addition to chain
    """
    
    def __init__(self, difficulty: int = 4):
        """
        Initialize the blockchain.
        
        Args:
            difficulty: Number of leading zeros required in hash (Proof-of-Work)
        """
        self.chain: List[Block] = []
        self.difficulty = difficulty
        self.pending_votes: List[Dict[str, Any]] = []
        
        # Create the genesis block (first block)
        self.create_genesis_block()
    
    def create_genesis_block(self) -> Block:
        """Create the first block in the chain (genesis block)."""
        genesis_block = Block(
            index=0,
            timestamp=time.time(),
            data=[{"message": "Genesis Block", "votes": []}],
            previous_hash="0" * 64,  # 64 zeros for genesis
            nonce=0
        )
        genesis_block.hash = genesis_block.calculate_hash()
        self.chain.append(genesis_block)
        return genesis_block
    
    def get_latest_block(self) -> Block:
        """Get the most recent block in the chain."""
        return self.chain[-1]
    
    def mine_block(self, data: List[Dict[str, Any]]) -> Block:
        """
        Mine a new block with the given data.
        
        This implements Proof-of-Work consensus:
        1. Create a new block with the data
        2. Try different nonce values until we find a hash with required difficulty
        3. Add the block to the chain
        
        Args:
            data: List of vote data to include in the block
            
        Returns:
            The newly mined block
        """
        previous_block = self.get_latest_block()
        new_block = Block(
            index=previous_block.index + 1,
            timestamp=time.time(),
            data=data,
            previous_hash=previous_block.hash,
            nonce=0
        )
        
        # Proof-of-Work: Find a hash with required number of leading zeros
        target = "0" * self.difficulty
        while new_block.hash[:self.difficulty] != target:
            new_block.nonce += 1
            new_block.hash = new_block.calculate_hash()
        
        print(f"Block mined! Hash: {new_block.hash}")
        self.chain.append(new_block)
        return new_block
    
    def add_vote(self, vote_data: Dict[str, Any]) -> None:
        """
        Add a vote to the pending votes list.
        
        Args:
            vote_data: Dictionary containing vote information
        """
        self.pending_votes.append(vote_data)
        
        # Mine a new block if we have enough votes (every 5 votes for demo)
        if len(self.pending_votes) >= 5:
            self.mine_pending_votes()
    
    def mine_pending_votes(self) -> Block:
        """
        Mine a new block with all pending votes.
        
        Returns:
            The newly mined block
        """
        if not self.pending_votes:
            return None
        
        votes_to_mine = self.pending_votes.copy()
        self.pending_votes.clear()
        return self.mine_block(votes_to_mine)
    
    def is_chain_valid(self) -> bool:
        """
        Validate the entire blockchain.
        
        Checks:
        1. Each block's hash is correctly calculated
        2. Each block points to the correct previous block
        3. Proof-of-Work is satisfied for each block
        
        Returns:
            True if chain is valid, False otherwise
        """
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]
            
            # Check if current block's hash is correct
            if current_block.hash != current_block.calculate_hash():
                print(f"Invalid hash at block {i}")
                return False
            
            # Check if current block points to correct previous block
            if current_block.previous_hash != previous_block.hash:
                print(f"Invalid previous hash at block {i}")
                return False
            
            # Check Proof-of-Work
            target = "0" * self.difficulty
            if current_block.hash[:self.difficulty] != target:
                print(f"Invalid Proof-of-Work at block {i}")
                return False
        
        return True
    
    def get_chain_data(self) -> List[Dict[str, Any]]:
        """
        Get the entire blockchain as a list of dictionaries.
        
        Returns:
            List of block dictionaries for JSON serialization
        """
        return [asdict(block) for block in self.chain]
    
    def get_block_by_index(self, index: int) -> Block:
        """
        Get a specific block by its index.
        
        Args:
            index: The index of the block to retrieve
            
        Returns:
            The block at the specified index, or None if not found
        """
        if 0 <= index < len(self.chain):
            return self.chain[index]
        return None
    
    def get_votes_from_block(self, block_index: int) -> List[Dict[str, Any]]:
        """
        Extract votes from a specific block.
        
        Args:
            block_index: Index of the block to extract votes from
            
        Returns:
            List of votes from the specified block
        """
        block = self.get_block_by_index(block_index)
        if block and block.data:
            return block.data
        return []
    
    def get_all_votes(self) -> List[Dict[str, Any]]:
        """
        Get all votes from the entire blockchain.
        
        Returns:
            List of all votes across all blocks
        """
        all_votes = []
        for block in self.chain:
            if block.data:
                all_votes.extend(block.data)
        return all_votes

# Example usage and testing
if __name__ == "__main__":
    # Create a new blockchain
    blockchain = Blockchain(difficulty=4)
    
    # Add some test votes
    test_votes = [
        {"voter_id": "user1", "candidate": "Alice", "timestamp": time.time()},
        {"voter_id": "user2", "candidate": "Bob", "timestamp": time.time()},
        {"voter_id": "user3", "candidate": "Alice", "timestamp": time.time()},
        {"voter_id": "user4", "candidate": "Charlie", "timestamp": time.time()},
        {"voter_id": "user5", "candidate": "Bob", "timestamp": time.time()}
    ]
    
    # Add votes to blockchain
    for vote in test_votes:
        blockchain.add_vote(vote)
    
    # Mine any remaining votes
    if blockchain.pending_votes:
        blockchain.mine_pending_votes()
    
    # Validate the chain
    print(f"Chain valid: {blockchain.is_chain_valid()}")
    print(f"Chain length: {len(blockchain.chain)}")
    
    # Print all blocks
    for i, block in enumerate(blockchain.chain):
        print(f"Block {i}: {block.hash[:20]}...") 