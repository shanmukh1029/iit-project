from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from dataclasses import asdict
import json
import time
import uuid
from datetime import datetime
from typing import Dict, Any, List

# Import our custom modules
from blockchain import Blockchain
from merkle_tree import VoteMerkleTree
from crypto_utils import VoteSignature, CryptoUtils
from database import Database

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # In production, use a secure secret key

# Initialize components
blockchain = Blockchain(difficulty=4)
db = Database()

# Available candidates for voting
CANDIDATES = ["Alice", "Bob", "Charlie", "Diana"]

@app.route('/')
def index():
    """Main landing page."""
    return render_template('landing.html')

@app.route('/dashboard')
def dashboard():
    """User dashboard."""
    if 'voter_id' not in session:
        flash('Please login first!', 'error')
        return redirect(url_for('login'))
    
    voter_id = session['voter_id']
    user = db.get_user(voter_id)
    user_votes = db.get_votes_by_voter(voter_id)
    stats = db.get_vote_statistics()
    
    return render_template('dashboard.html', 
                         user=user, 
                         votes=user_votes, 
                         candidates=CANDIDATES,
                         stats=stats)

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page."""
    if request.method == 'POST':
        voter_id = request.form.get('voter_id')
        username = request.form.get('username')
        email = request.form.get('email')
        
        if not all([voter_id, username, email]):
            flash('All fields are required!', 'error')
            return render_template('register.html')
        
        # Generate cryptographic keys for the user
        voter_signature = VoteSignature(voter_id)
        public_key = voter_signature.key_pair.get_public_key_pem()
        
        # Add user to database
        if db.add_user(voter_id, username, email, public_key):
            flash('Registration successful! You can now vote.', 'success')
            return redirect(url_for('login'))
        else:
            flash('User already exists or registration failed!', 'error')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login page."""
    if request.method == 'POST':
        voter_id = request.form.get('voter_id')
        
        user = db.get_user(voter_id)
        if user:
            session['voter_id'] = voter_id
            session['username'] = user['username']
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid voter ID!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """User logout."""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))



@app.route('/vote', methods=['POST'])
def cast_vote():
    """Cast a vote."""
    if 'voter_id' not in session:
        return jsonify({'success': False, 'message': 'Please login first!'})
    
    voter_id = session['voter_id']
    candidate = request.form.get('candidate')
    
    if not candidate or candidate not in CANDIDATES:
        return jsonify({'success': False, 'message': 'Invalid candidate!'})
    
    # Check if user has already voted
    existing_votes = db.get_votes_by_voter(voter_id)
    if existing_votes:
        return jsonify({'success': False, 'message': 'You have already voted!'})
    
    # Create vote data
    vote_data = {
        'candidate': candidate,
        'timestamp': time.time()
    }
    
    # Sign the vote
    voter_signature = VoteSignature(voter_id)
    signed_vote = voter_signature.sign_vote(vote_data)
    
    # Hash the vote
    vote_hash = CryptoUtils.hash_vote(signed_vote)
    signed_vote['vote_hash'] = vote_hash
    
    # Add vote to blockchain
    blockchain.add_vote(signed_vote)
    
    # Add vote to database
    if db.add_vote(signed_vote):
        flash('Vote cast successfully!', 'success')
        return jsonify({'success': True, 'message': 'Vote cast successfully!'})
    else:
        return jsonify({'success': False, 'message': 'Failed to record vote!'})

@app.route('/blockchain')
def view_blockchain():
    """View the blockchain."""
    # Get blocks from database first
    db_blocks = db.get_all_blocks()
    if db_blocks:
        # Use database blocks which have the proper vote structure
        blocks = db_blocks
    else:
        # If no blocks in database, get from blockchain object
        blocks = blockchain.get_chain_data()
    
    return render_template('blockchain.html', blocks=blocks)

@app.route('/votes')
def view_votes():
    """View all votes."""
    votes = db.get_all_votes()
    return render_template('votes.html', votes=votes)

@app.route('/verify/<vote_hash>')
def verify_vote(vote_hash):
    """Verify a specific vote."""
    vote = db.get_vote(vote_hash)
    if not vote:
        flash('Vote not found!', 'error')
        return redirect(url_for('view_votes'))
    
    # Get all votes for Merkle tree verification
    all_votes = db.get_all_votes()
    
    # Create Merkle tree with all votes
    vote_tree = VoteMerkleTree(all_votes)
    
    # Find the vote index in the list
    vote_index = None
    for i, v in enumerate(all_votes):
        if v['vote_hash'] == vote_hash:
            vote_index = i
            break
    
    if vote_index is not None:
        # Generate Merkle proof
        proof = vote_tree.get_vote_proof(vote_index)
        
        # Verify the vote
        is_verified = vote_tree.verify_vote(vote, proof)
        
        # Store verification result
        db.add_vote_verification(
            vote_hash, 
            json.dumps(proof), 
            vote_tree.get_root_hash(),
            is_verified
        )
        
        return render_template('verify_vote.html', 
                             vote=vote, 
                             proof=proof, 
                             is_verified=is_verified,
                             root_hash=vote_tree.get_root_hash())
    else:
        flash('Vote not found in Merkle tree!', 'error')
        return redirect(url_for('view_votes'))

@app.route('/api/blockchain')
def api_blockchain():
    """API endpoint to get blockchain data."""
    blocks = blockchain.get_chain_data()
    return jsonify({
        'chain': blocks,
        'length': len(blocks),
        'is_valid': blockchain.is_chain_valid()
    })

@app.route('/api/votes')
def api_votes():
    """API endpoint to get all votes."""
    votes = db.get_all_votes()
    return jsonify(votes)

@app.route('/api/statistics')
def api_statistics():
    """API endpoint to get voting statistics."""
    stats = db.get_vote_statistics()
    return jsonify(stats)

@app.route('/api/mine', methods=['GET', 'POST'])
def api_mine():
    """API endpoint to mine pending votes."""
    if blockchain.pending_votes:
        block = blockchain.mine_pending_votes()
        if block:
            # Add block to database
            db.add_block(asdict(block))
            return jsonify({
                'success': True,
                'message': f'Block {block.index} mined successfully!',
                'block': asdict(block)
            })
    
    return jsonify({
        'success': False,
        'message': 'No pending votes to mine!'
    })

@app.route('/about')
def about():
    """About page explaining the system."""
    return render_template('about.html')

@app.route('/demo')
def demo():
    """Demo page with sample data."""
    # Add some demo votes if no votes exist
    if not db.get_all_votes():
        demo_voters = [
            ("demo1", "Alice Demo", "alice@demo.com"),
            ("demo2", "Bob Demo", "bob@demo.com"),
            ("demo3", "Charlie Demo", "charlie@demo.com"),
            ("demo4", "Diana Demo", "diana@demo.com"),
            ("demo5", "Eve Demo", "eve@demo.com")
        ]
        
        for voter_id, username, email in demo_voters:
            db.add_user(voter_id, username, email)
        
        # Add demo votes
        demo_votes = [
            ("demo1", "Alice"),
            ("demo2", "Bob"),
            ("demo3", "Alice"),
            ("demo4", "Charlie"),
            ("demo5", "Bob")
        ]
        
        for voter_id, candidate in demo_votes:
            vote_data = {'candidate': candidate, 'timestamp': time.time()}
            voter_signature = VoteSignature(voter_id)
            signed_vote = voter_signature.sign_vote(vote_data)
            vote_hash = CryptoUtils.hash_vote(signed_vote)
            signed_vote['vote_hash'] = vote_hash
            
            blockchain.add_vote(signed_vote)
            db.add_vote(signed_vote)
        
        # Mine the votes
        if blockchain.pending_votes:
            block = blockchain.mine_pending_votes()
            if block:
                db.add_block(asdict(block))
    
    return redirect(url_for('index'))

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    print("🚀 Starting Blockchain Voting System...")
    print("📊 System initialized with:")
    print(f"   - Blockchain difficulty: {blockchain.difficulty}")
    print(f"   - Available candidates: {', '.join(CANDIDATES)}")
    print(f"   - Database: {db.db_path}")
    print("\n🌐 Web interface available at: http://localhost:8080")
    print("📚 API endpoints:")
    print("   - GET /api/blockchain - View blockchain data")
    print("   - GET /api/votes - View all votes")
    print("   - GET /api/statistics - View voting statistics")
    print("   - POST /api/mine - Mine pending votes")
    print("\n✨ Happy voting!")
    
    app.run(debug=True, host='0.0.0.0', port=8080)