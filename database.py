import sqlite3
import json
import time
from typing import List, Dict, Any, Optional
from dataclasses import asdict

class Database:
    """
    Database layer for the voting system.
    
    Manages:
    - User registration and authentication
    - Vote storage and retrieval
    - Blockchain data persistence
    - Vote verification records
    """
    
    def __init__(self, db_path: str = "voting_system.db"):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    voter_id TEXT UNIQUE NOT NULL,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    public_key TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            ''')
            
            # Votes table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS votes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    voter_id TEXT NOT NULL,
                    candidate TEXT NOT NULL,
                    vote_hash TEXT UNIQUE NOT NULL,
                    signature TEXT,
                    public_key TEXT,
                    block_index INTEGER,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (voter_id) REFERENCES users (voter_id)
                )
            ''')
            
            # Blockchain table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS blockchain (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    block_index INTEGER UNIQUE NOT NULL,
                    block_hash TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    nonce INTEGER NOT NULL,
                    data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Vote verification table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS vote_verifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vote_hash TEXT NOT NULL,
                    merkle_proof TEXT,
                    root_hash TEXT NOT NULL,
                    is_verified BOOLEAN DEFAULT 0,
                    verified_at TIMESTAMP,
                    FOREIGN KEY (vote_hash) REFERENCES votes (vote_hash)
                )
            ''')
            
            conn.commit()
    
    def add_user(self, voter_id: str, username: str, email: str, 
                 public_key: str = None) -> bool:
        """
        Add a new user to the database.
        
        Args:
            voter_id: Unique voter identifier
            username: User's username
            email: User's email address
            public_key: User's public key for digital signatures
            
        Returns:
            True if user added successfully, False otherwise
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO users (voter_id, username, email, public_key)
                    VALUES (?, ?, ?, ?)
                ''', (voter_id, username, email, public_key))
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            print(f"User {voter_id} already exists")
            return False
        except Exception as e:
            print(f"Error adding user: {e}")
            return False
    
    def get_user(self, voter_id: str) -> Optional[Dict[str, Any]]:
        """
        Get user information by voter ID.
        
        Args:
            voter_id: Voter ID to look up
            
        Returns:
            User dictionary or None if not found
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT voter_id, username, email, public_key, created_at, is_active
                FROM users WHERE voter_id = ?
            ''', (voter_id,))
            
            row = cursor.fetchone()
            if row:
                return {
                    'voter_id': row[0],
                    'username': row[1],
                    'email': row[2],
                    'public_key': row[3],
                    'created_at': row[4],
                    'is_active': bool(row[5])
                }
            return None
    
    def get_all_users(self) -> List[Dict[str, Any]]:
        """Get all registered users."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT voter_id, username, email, created_at, is_active
                FROM users ORDER BY created_at DESC
            ''')
            
            users = []
            for row in cursor.fetchall():
                users.append({
                    'voter_id': row[0],
                    'username': row[1],
                    'email': row[2],
                    'created_at': row[3],
                    'is_active': bool(row[4])
                })
            return users
    
    def add_vote(self, vote_data: Dict[str, Any]) -> bool:
        """
        Add a vote to the database.
        
        Args:
            vote_data: Dictionary containing vote information
            
        Returns:
            True if vote added successfully, False otherwise
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO votes (voter_id, candidate, vote_hash, signature, 
                                     public_key, block_index, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    vote_data.get('voter_id'),
                    vote_data.get('candidate'),
                    vote_data.get('vote_hash'),
                    vote_data.get('signature'),
                    vote_data.get('public_key'),
                    vote_data.get('block_index'),
                    vote_data.get('timestamp', time.time())
                ))
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            print(f"Vote with hash {vote_data.get('vote_hash')} already exists")
            return False
        except Exception as e:
            print(f"Error adding vote: {e}")
            return False
    
    def get_vote(self, vote_hash: str) -> Optional[Dict[str, Any]]:
        """
        Get vote information by vote hash.
        
        Args:
            vote_hash: Hash of the vote to look up
            
        Returns:
            Vote dictionary or None if not found
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT voter_id, candidate, vote_hash, signature, public_key,
                       block_index, timestamp
                FROM votes WHERE vote_hash = ?
            ''', (vote_hash,))
            
            row = cursor.fetchone()
            if row:
                return {
                    'voter_id': row[0],
                    'candidate': row[1],
                    'vote_hash': row[2],
                    'signature': row[3],
                    'public_key': row[4],
                    'block_index': row[5],
                    'timestamp': row[6]
                }
            return None
    
    def get_votes_by_voter(self, voter_id: str) -> List[Dict[str, Any]]:
        """Get all votes cast by a specific voter."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT voter_id, candidate, vote_hash, block_index, timestamp
                FROM votes WHERE voter_id = ? ORDER BY timestamp DESC
            ''', (voter_id,))
            
            votes = []
            for row in cursor.fetchall():
                votes.append({
                    'voter_id': row[0],
                    'candidate': row[1],
                    'vote_hash': row[2],
                    'block_index': row[3],
                    'timestamp': row[4]
                })
            return votes
    
    def get_all_votes(self) -> List[Dict[str, Any]]:
        """Get all votes in the system."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT voter_id, candidate, vote_hash, block_index, timestamp
                FROM votes ORDER BY timestamp DESC
            ''')
            
            votes = []
            for row in cursor.fetchall():
                votes.append({
                    'voter_id': row[0],
                    'candidate': row[1],
                    'vote_hash': row[2],
                    'block_index': row[3],
                    'timestamp': row[4]
                })
            return votes
    
    def add_block(self, block_data: Dict[str, Any]) -> bool:
        """
        Add a blockchain block to the database.
        
        Args:
            block_data: Dictionary containing block information
            
        Returns:
            True if block added successfully, False otherwise
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO blockchain (block_index, block_hash, previous_hash,
                                         timestamp, nonce, data)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    block_data.get('index'),
                    block_data.get('hash'),
                    block_data.get('previous_hash'),
                    block_data.get('timestamp'),
                    block_data.get('nonce'),
                    json.dumps(block_data.get('data', []))
                ))
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            print(f"Block {block_data.get('index')} already exists")
            return False
        except Exception as e:
            print(f"Error adding block: {e}")
            return False
    
    def get_block(self, block_index: int) -> Optional[Dict[str, Any]]:
        """
        Get block information by block index.
        
        Args:
            block_index: Index of the block to retrieve
            
        Returns:
            Block dictionary or None if not found
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT block_index, block_hash, previous_hash, timestamp, nonce, data
                FROM blockchain WHERE block_index = ?
            ''', (block_index,))
            
            row = cursor.fetchone()
            if row:
                return {
                    'index': row[0],
                    'hash': row[1],
                    'previous_hash': row[2],
                    'timestamp': row[3],
                    'nonce': row[4],
                    'data': json.loads(row[5])
                }
            return None
    
    def get_all_blocks(self) -> List[Dict[str, Any]]:
        """Get all blocks in the blockchain."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT block_index, block_hash, previous_hash, timestamp, nonce, data
                FROM blockchain ORDER BY block_index ASC
            ''')
            
            blocks = []
            for row in cursor.fetchall():
                blocks.append({
                    'index': row[0],
                    'hash': row[1],
                    'previous_hash': row[2],
                    'timestamp': row[3],
                    'nonce': row[4],
                    'data': json.loads(row[5])
                })
            return blocks
    
    def add_vote_verification(self, vote_hash: str, merkle_proof: str, 
                             root_hash: str, is_verified: bool = True) -> bool:
        """
        Add vote verification record.
        
        Args:
            vote_hash: Hash of the vote being verified
            merkle_proof: JSON string of Merkle proof
            root_hash: Root hash of the Merkle tree
            is_verified: Whether the vote was verified successfully
            
        Returns:
            True if verification record added successfully, False otherwise
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO vote_verifications (vote_hash, merkle_proof, root_hash,
                                                  is_verified, verified_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    vote_hash,
                    merkle_proof,
                    root_hash,
                    is_verified,
                    time.time() if is_verified else None
                ))
                conn.commit()
                return True
        except Exception as e:
            print(f"Error adding vote verification: {e}")
            return False
    
    def get_vote_verification(self, vote_hash: str) -> Optional[Dict[str, Any]]:
        """Get vote verification record by vote hash."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT vote_hash, merkle_proof, root_hash, is_verified, verified_at
                FROM vote_verifications WHERE vote_hash = ?
            ''', (vote_hash,))
            
            row = cursor.fetchone()
            if row:
                return {
                    'vote_hash': row[0],
                    'merkle_proof': row[1],
                    'root_hash': row[2],
                    'is_verified': bool(row[3]),
                    'verified_at': row[4]
                }
            return None
    
    def get_vote_statistics(self) -> Dict[str, Any]:
        """Get voting statistics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Total votes
            cursor.execute('SELECT COUNT(*) FROM votes')
            total_votes = cursor.fetchone()[0]
            
            # Votes by candidate
            cursor.execute('''
                SELECT candidate, COUNT(*) as vote_count
                FROM votes GROUP BY candidate ORDER BY vote_count DESC
            ''')
            candidate_votes = {}
            for row in cursor.fetchall():
                candidate_votes[row[0]] = row[1]
            
            # Total users
            cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
            total_users = cursor.fetchone()[0]
            
            # Total blocks
            cursor.execute('SELECT COUNT(*) FROM blockchain')
            total_blocks = cursor.fetchone()[0]
            
            return {
                'total_votes': total_votes,
                'total_users': total_users,
                'total_blocks': total_blocks,
                'candidate_votes': candidate_votes
            }

# Example usage and testing
if __name__ == "__main__":
    # Initialize database
    db = Database()
    
    # Add test user
    user_added = db.add_user("user1", "alice", "alice@example.com")
    print(f"User added: {user_added}")
    
    # Get user
    user = db.get_user("user1")
    print(f"Retrieved user: {user}")
    
    # Add test vote
    vote_data = {
        'voter_id': 'user1',
        'candidate': 'Alice',
        'vote_hash': 'abc123',
        'signature': 'sig123',
        'public_key': 'key123',
        'block_index': 1,
        'timestamp': time.time()
    }
    vote_added = db.add_vote(vote_data)
    print(f"Vote added: {vote_added}")
    
    # Get vote
    vote = db.get_vote('abc123')
    print(f"Retrieved vote: {vote}")
    
    # Get statistics
    stats = db.get_vote_statistics()
    print(f"Vote statistics: {stats}") 