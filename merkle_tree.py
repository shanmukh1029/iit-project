import hashlib
import json
from typing import List, Dict, Any, Optional, Tuple

class MerkleNode:
    """
    Represents a node in the Merkle tree.
    
    A Merkle tree is a binary tree where:
    - Leaf nodes contain the hash of data items (votes)
    - Internal nodes contain the hash of their children
    - Root hash can be used to verify any data item
    """
    
    def __init__(self, data: str = "", left: Optional['MerkleNode'] = None, 
                 right: Optional['MerkleNode'] = None):
        """
        Initialize a Merkle tree node.
        
        Args:
            data: Hash of the data (for leaf nodes) or combined hash (for internal nodes)
            left: Left child node
            right: Right child node
        """
        self.data = data
        self.left = left
        self.right = right
        self.parent = None
        
        # Set parent references
        if left:
            left.parent = self
        if right:
            right.parent = self
    
    def is_leaf(self) -> bool:
        """Check if this node is a leaf node."""
        return self.left is None and self.right is None
    
    def get_hash(self) -> str:
        """Get the hash of this node."""
        return self.data

class MerkleTree:
    """
    Merkle Tree implementation for efficient vote verification.
    
    Benefits of Merkle Trees in blockchain:
    1. **Efficient Verification**: Can prove a vote exists without revealing all votes
    2. **Compact Proofs**: Small proof size regardless of tree size
    3. **Tamper Detection**: Any change in data changes the root hash
    4. **Scalability**: Works with large datasets efficiently
    """
    
    def __init__(self, data_items: List[Dict[str, Any]]):
        """
        Initialize Merkle tree with data items.
        
        Args:
            data_items: List of vote data to include in the tree
        """
        self.leaves = []
        self.root = None
        
        # Create leaf nodes from data items
        for item in data_items:
            # Convert item to string and hash it
            item_str = json.dumps(item, sort_keys=True)
            item_hash = hashlib.sha256(item_str.encode()).hexdigest()
            leaf = MerkleNode(data=item_hash)
            self.leaves.append(leaf)
        
        # Build the tree
        if self.leaves:
            self.root = self._build_tree(self.leaves)
    
    def _build_tree(self, nodes: List[MerkleNode]) -> MerkleNode:
        """
        Recursively build the Merkle tree from leaf nodes.
        
        Args:
            nodes: List of nodes at current level
            
        Returns:
            Root node of the built tree
        """
        if len(nodes) == 1:
            return nodes[0]
        
        # Create parent level
        parents = []
        for i in range(0, len(nodes), 2):
            left = nodes[i]
            right = nodes[i + 1] if i + 1 < len(nodes) else left
            
            # Combine left and right hashes
            combined_hash = left.get_hash() + right.get_hash()
            parent_hash = hashlib.sha256(combined_hash.encode()).hexdigest()
            
            parent = MerkleNode(data=parent_hash, left=left, right=right)
            parents.append(parent)
        
        # Recursively build next level
        return self._build_tree(parents)
    
    def get_root_hash(self) -> str:
        """Get the root hash of the Merkle tree."""
        return self.root.get_hash() if self.root else ""
    
    def generate_proof(self, index: int) -> List[Tuple[str, bool]]:
        """
        Generate a Merkle proof for a specific leaf.
        
        A Merkle proof consists of sibling hashes and their positions
        that allow verification of a leaf without revealing the entire tree.
        
        Args:
            index: Index of the leaf to generate proof for
            
        Returns:
            List of (hash, is_right) tuples representing the proof path
        """
        if not self.leaves or index >= len(self.leaves):
            return []
        
        proof = []
        current = self.leaves[index]
        
        # Traverse up the tree, collecting sibling hashes
        while current.parent:
            parent = current.parent
            if current == parent.left:
                # Current is left child, add right sibling
                proof.append((parent.right.get_hash(), True))
            else:
                # Current is right child, add left sibling
                proof.append((parent.left.get_hash(), False))
            current = parent
        
        return proof
    
    def verify_proof(self, leaf_data: Dict[str, Any], proof: List[Tuple[str, bool]], 
                    root_hash: str) -> bool:
        """
        Verify a Merkle proof.
        
        Args:
            leaf_data: The original data item being verified
            proof: List of (hash, is_right) tuples from generate_proof
            root_hash: The expected root hash
            
        Returns:
            True if proof is valid, False otherwise
        """
        # Hash the leaf data
        leaf_str = json.dumps(leaf_data, sort_keys=True)
        current_hash = hashlib.sha256(leaf_str.encode()).hexdigest()
        
        # Reconstruct the path to root using the proof
        for sibling_hash, is_right in proof:
            if is_right:
                # Current hash is left, sibling is right
                combined = current_hash + sibling_hash
            else:
                # Current hash is right, sibling is left
                combined = sibling_hash + current_hash
            
            current_hash = hashlib.sha256(combined.encode()).hexdigest()
        
        return current_hash == root_hash
    
    def get_all_leaves(self) -> List[Dict[str, Any]]:
        """Get all leaf data items (for demonstration purposes)."""
        # In a real implementation, you'd store the original data
        # For this demo, we'll return placeholder data
        return [{"index": i, "hash": leaf.get_hash()} 
                for i, leaf in enumerate(self.leaves)]
    
    def print_tree(self, node: Optional[MerkleNode] = None, level: int = 0) -> None:
        """
        Print the Merkle tree structure (for debugging).
        
        Args:
            node: Current node to print
            level: Current depth level
        """
        if node is None:
            node = self.root
        
        if node is None:
            return
        
        indent = "  " * level
        print(f"{indent}{node.get_hash()[:16]}...")
        
        if node.left:
            self.print_tree(node.left, level + 1)
        if node.right and node.right != node.left:
            self.print_tree(node.right, level + 1)

class VoteMerkleTree(MerkleTree):
    """
    Specialized Merkle tree for vote verification.
    
    This extends the basic Merkle tree with vote-specific functionality.
    """
    
    def __init__(self, votes: List[Dict[str, Any]]):
        """
        Initialize with vote data.
        
        Args:
            votes: List of vote dictionaries
        """
        self.votes = votes
        super().__init__(votes)
    
    def verify_vote(self, vote: Dict[str, Any], proof: List[Tuple[str, bool]]) -> bool:
        """
        Verify that a specific vote exists in the tree.
        
        Args:
            vote: The vote to verify
            proof: Merkle proof for the vote
            
        Returns:
            True if vote is verified, False otherwise
        """
        return self.verify_proof(vote, proof, self.get_root_hash())
    
    def get_vote_proof(self, vote_index: int) -> List[Tuple[str, bool]]:
        """
        Get proof for a specific vote by index.
        
        Args:
            vote_index: Index of the vote in the original list
            
        Returns:
            Merkle proof for the vote
        """
        return self.generate_proof(vote_index)
    
    def get_vote_count(self) -> int:
        """Get the total number of votes in the tree."""
        return len(self.votes)

# Example usage and testing
if __name__ == "__main__":
    # Create sample vote data
    sample_votes = [
        {"voter_id": "user1", "candidate": "Alice", "timestamp": 1234567890},
        {"voter_id": "user2", "candidate": "Bob", "timestamp": 1234567891},
        {"voter_id": "user3", "candidate": "Alice", "timestamp": 1234567892},
        {"voter_id": "user4", "candidate": "Charlie", "timestamp": 1234567893},
        {"voter_id": "user5", "candidate": "Bob", "timestamp": 1234567894}
    ]
    
    # Create Merkle tree
    vote_tree = VoteMerkleTree(sample_votes)
    
    print("Merkle Tree Root Hash:", vote_tree.get_root_hash())
    print("Tree Structure:")
    vote_tree.print_tree()
    
    # Test proof generation and verification
    test_vote = sample_votes[2]  # Third vote
    proof = vote_tree.get_vote_proof(2)
    
    print(f"\nProof for vote {test_vote}:")
    for i, (hash_val, is_right) in enumerate(proof):
        print(f"  Step {i}: {'Right' if is_right else 'Left'} sibling: {hash_val[:16]}...")
    
    # Verify the proof
    is_valid = vote_tree.verify_vote(test_vote, proof)
    print(f"\nVote verification: {'SUCCESS' if is_valid else 'FAILED'}")
    
    # Test with invalid vote
    invalid_vote = {"voter_id": "fake", "candidate": "Fake", "timestamp": 999999999}
    is_valid_invalid = vote_tree.verify_vote(invalid_vote, proof)
    print(f"Invalid vote verification: {'SUCCESS' if is_valid_invalid else 'FAILED'}") 