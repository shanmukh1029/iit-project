// Main JavaScript for Blockchain Voting System

$(document).ready(function() {
    // Initialize theme first
    initTheme();
    
    // Add click handler for theme toggle
    $('#themeToggle').on('click', function(e) {
        e.preventDefault();
        toggleTheme();
    });
    
    // Initialize tooltips
    $('[data-bs-toggle="tooltip"]').tooltip();
    
    // Initialize popovers
    $('[data-bs-toggle="popover"]').popover();
    
    // Add fade-in animation to cards
    $('.card').addClass('fade-in');
    
    // Auto-hide alerts after 5 seconds
    setTimeout(function() {
        $('.alert').fadeOut('slow');
    }, 5000);
    
    // Blockchain status updates
    updateBlockchainStatus();
    setInterval(updateBlockchainStatus, 30000); // Update every 30 seconds
    
    // Hash copy functionality
    $('.hash-display').click(function() {
        const hash = $(this).text();
        navigator.clipboard.writeText(hash).then(function() {
            showToast('Hash copied to clipboard!', 'success');
        });
    });
    
    // Vote form validation
    $('#voteForm').on('submit', function(e) {
        const candidate = $('#candidate').val();
        if (!candidate) {
            showToast('Please select a candidate!', 'error');
            e.preventDefault();
            return false;
        }
        
        // Show confirmation dialog
        if (!confirm('Are you sure you want to cast your vote for ' + candidate + '? This action cannot be undone.')) {
            e.preventDefault();
            return false;
        }
    });
    
    // Real-time vote counter
    updateVoteCounter();
    setInterval(updateVoteCounter, 10000); // Update every 10 seconds
});

// Update blockchain status
function updateBlockchainStatus() {
    $.get('/api/blockchain')
        .done(function(data) {
            $('#blockCount').text(data.length);
            $('#chainValid').html(data.is_valid ? 
                '<span class="text-success">✓ Valid</span>' : 
                '<span class="text-danger">✗ Invalid</span>');
        })
        .fail(function() {
            console.log('Failed to update blockchain status');
        });
}

// Update vote counter
function updateVoteCounter() {
    $.get('/api/statistics')
        .done(function(data) {
            $('#voteCount').text(data.total_votes);
            updateVoteProgress(data);
        })
        .fail(function() {
            console.log('Failed to update vote counter');
        });
}

// Update vote progress bars
function updateVoteProgress(data) {
    if (data.candidate_votes) {
        const totalVotes = data.total_votes;
        Object.keys(data.candidate_votes).forEach(function(candidate) {
            const votes = data.candidate_votes[candidate];
            const percentage = totalVotes > 0 ? (votes / totalVotes * 100) : 0;
            
            // Update progress bar if it exists
            const progressBar = $(`.progress-bar[data-candidate="${candidate}"]`);
            if (progressBar.length) {
                progressBar.css('width', percentage + '%');
                progressBar.text(votes + ' votes');
            }
        });
    }
}

// Show toast notification
function showToast(message, type = 'info') {
    const toastClass = type === 'error' ? 'bg-danger' : 
                      type === 'success' ? 'bg-success' : 'bg-info';
    
    const toast = $(`
        <div class="toast align-items-center text-white ${toastClass} border-0" role="alert">
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `);
    
    // Add toast container if it doesn't exist
    if ($('#toastContainer').length === 0) {
        $('body').append('<div id="toastContainer" class="toast-container position-fixed top-0 end-0 p-3"></div>');
    }
    
    $('#toastContainer').append(toast);
    const bsToast = new bootstrap.Toast(toast[0]);
    bsToast.show();
    
    // Remove toast after it's hidden
    toast.on('hidden.bs.toast', function() {
        $(this).remove();
    });
}

// Blockchain visualization
function createBlockchainVisual() {
    const container = $('.blockchain-visual');
    if (container.length === 0) return;
    
    $.get('/api/blockchain')
        .done(function(data) {
            container.empty();
            
            data.chain.forEach(function(block, index) {
                const blockElement = $(`
                    <div class="block-item">
                        <div class="card">
                            <div class="card-body">
                                <h6>Block #${block.index}</h6>
                                <p class="text-muted">Hash: ${block.hash.substring(0, 20)}...</p>
                                <p class="text-muted">Votes: ${block.data ? block.data.length : 0}</p>
                            </div>
                        </div>
                    </div>
                `);
                
                container.append(blockElement);
                
                // Add animation delay
                blockElement.css('animation-delay', (index * 0.2) + 's');
                blockElement.addClass('fade-in');
            });
        });
}

// Vote verification
function verifyVote(voteHash) {
    $.get(`/verify/${voteHash}`)
        .done(function(data) {
            showToast('Vote verification completed!', 'success');
        })
        .fail(function() {
            showToast('Vote verification failed!', 'error');
        });
}

// Mining simulation
function simulateMining() {
    const mineButton = $('#mineButton');
    const originalText = mineButton.text();
    
    mineButton.prop('disabled', true);
    mineButton.html('<span class="loading"></span> Mining...');
    
    // Simulate mining process
    let progress = 0;
    const miningInterval = setInterval(function() {
        progress += Math.random() * 20;
        if (progress >= 100) {
            clearInterval(miningInterval);
            mineButton.html('<i class="fas fa-check me-2"></i>Mined!');
            setTimeout(function() {
                mineButton.prop('disabled', false);
                mineButton.html(originalText);
                updateBlockchainStatus();
            }, 1000);
        }
    }, 100);
}

// Form validation helpers
function validateVoterId(voterId) {
    return voterId.length >= 3 && /^[a-zA-Z0-9_-]+$/.test(voterId);
}

function validateEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

// Add form validation
$('form').on('submit', function() {
    const voterId = $('input[name="voter_id"]').val();
    const email = $('input[name="email"]').val();
    
    if (voterId && !validateVoterId(voterId)) {
        showToast('Invalid voter ID format!', 'error');
        return false;
    }
    
    if (email && !validateEmail(email)) {
        showToast('Invalid email format!', 'error');
        return false;
    }
});

// Responsive table handling
function handleResponsiveTables() {
    $('.table-responsive').each(function() {
        const table = $(this).find('table');
        const headers = table.find('thead th');
        
        table.find('tbody tr').each(function() {
            $(this).find('td').each(function(index) {
                if (index < headers.length) {
                    $(this).attr('data-label', headers.eq(index).text());
                }
            });
        });
    });
}

// Initialize responsive tables
handleResponsiveTables();

// Theme management
function initTheme() {
    const savedTheme = localStorage.getItem('theme') || 'light';
    setTheme(savedTheme);
}

function setTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
    
    // Update toggle button icon
    const themeIcon = document.getElementById('themeIcon');
    if (themeIcon) {
        themeIcon.className = theme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
    }
    
    // Update toggle button title
    const themeToggle = document.getElementById('themeToggle');
    if (themeToggle) {
        themeToggle.title = theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode';
    }
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme') || 'light';
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    setTheme(newTheme);
    
    // Show toast notification
    showToast(`Switched to ${newTheme === 'dark' ? 'Dark' : 'Light'} Mode!`, 'success');
}



// Export functions for global access
window.blockchainVoting = {
    showToast: showToast,
    updateBlockchainStatus: updateBlockchainStatus,
    verifyVote: verifyVote,
    simulateMining: simulateMining,
    toggleTheme: toggleTheme,
    setTheme: setTheme
}; 