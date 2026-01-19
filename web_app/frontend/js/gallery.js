// ============================================================================
// Gallery Page Logic
// ============================================================================

(function () {
    'use strict';

    let allVideos = [];
    let filteredVideos = [];

    // DOM Elements
    const videoGrid = document.getElementById('video-grid');
    const loadingState = document.getElementById('loading-state');
    const emptyState = document.getElementById('empty-state');
    const searchInput = document.getElementById('search-input');
    const sortSelect = document.getElementById('sort-select');
    const totalVideosEl = document.getElementById('total-videos');
    const totalSizeEl = document.getElementById('total-size');
    const latestTimeEl = document.getElementById('latest-time');

    // ========================================================================
    // Load Videos
    // ========================================================================

    async function loadVideos() {
        try {
            loadingState.classList.remove('hidden');
            emptyState.classList.add('hidden');
            videoGrid.innerHTML = '';

            const response = await fetch('/api/videos/list');
            if (!response.ok) throw new Error('Failed to load videos');

            const data = await response.json();
            allVideos = data.videos || [];

            updateStats();
            filterAndSort();

        } catch (error) {
            console.error('Error loading videos:', error);
            loadingState.classList.add('hidden');
            emptyState.classList.remove('hidden');
        }
    }

    // ========================================================================
    // Update Stats
    // ========================================================================

    function updateStats() {
        totalVideosEl.textContent = allVideos.length;

        const totalBytes = allVideos.reduce((sum, v) => sum + (v.size || 0), 0);
        const totalMB = (totalBytes / 1024 / 1024).toFixed(1);
        totalSizeEl.textContent = `${totalMB} MB`;

        if (allVideos.length > 0) {
            const latest = new Date(allVideos[0].created_at);
            latestTimeEl.textContent = formatTimeAgo(latest);
        }
    }

    // ========================================================================
    // Filter and Sort
    // ========================================================================

    function filterAndSort() {
        const searchTerm = searchInput.value.toLowerCase();
        const sortBy = sortSelect.value;

        // Filter
        filteredVideos = allVideos.filter(video => {
            const searchText = `${video.prompt} ${video.job_id}`.toLowerCase();
            return searchText.includes(searchTerm);
        });

        // Sort
        filteredVideos.sort((a, b) => {
            switch (sortBy) {
                case 'newest':
                    return new Date(b.created_at) - new Date(a.created_at);
                case 'oldest':
                    return new Date(a.created_at) - new Date(b.created_at);
                case 'largest':
                    return (b.size || 0) - (a.size || 0);
                case 'smallest':
                    return (a.size || 0) - (b.size || 0);
                default:
                    return 0;
            }
        });

        renderVideos();
    }

    // ========================================================================
    // Render Videos
    // ========================================================================

    function renderVideos() {
        loadingState.classList.add('hidden');

        if (filteredVideos.length === 0) {
            emptyState.classList.remove('hidden');
            videoGrid.innerHTML = '';
            return;
        }

        emptyState.classList.add('hidden');

        videoGrid.innerHTML = filteredVideos.map(video => `
            <div class="card" style="overflow: hidden;">
                <!-- Video Player -->
                <video 
                    src="${video.url}" 
                    controls 
                    preload="metadata"
                    style="width: 100%; aspect-ratio: 16/9; background: #000; border-radius: var(--radius-sm);"
                    poster="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='100' height='100'%3E%3Crect fill='%23000' width='100' height='100'/%3E%3C/svg%3E"
                ></video>

                <!-- Info -->
                <div style="padding: 1rem;">
                    <div class="text-muted" style="font-size: 0.75rem; margin-bottom: 0.5rem;">
                        ${formatTimeAgo(new Date(video.created_at))}
                    </div>
                    
                    <div style="font-size: 0.875rem; margin-bottom: 0.75rem; line-height: 1.4;">
                        ${video.prompt.length > 80 ? video.prompt.substring(0, 80) + '...' : video.prompt}
                    </div>

                    <div class="flex" style="gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.75rem;">
                        <span class="badge badge-info">${video.width}x${video.height}</span>
                        <span class="badge badge-info">${video.num_frames} frames</span>
                        <span class="badge badge-success">${formatFileSize(video.size)}</span>
                    </div>

                    <div class="flex" style="gap: 0.5rem;">
                        <a href="${video.url}" download class="btn btn-sm btn-primary" style="flex: 1;">
                            ⬇️ Download
                        </a>
                        <button onclick="copyLink('${video.url}')" class="btn btn-sm btn-secondary">
                            🔗 Copy Link
                        </button>
                    </div>

                    <div class="text-muted" style="font-size: 0.7rem; margin-top: 0.5rem;">
                        Job ID: ${video.job_id.substring(0, 8)}
                    </div>
                </div>
            </div>
        `).join('');
    }

    // ========================================================================
    // Helper Functions
    // ========================================================================

    function formatFileSize(bytes) {
        if (!bytes) return '0 B';
        const mb = bytes / 1024 / 1024;
        if (mb < 1) return `${(bytes / 1024).toFixed(1)} KB`;
        return `${mb.toFixed(1)} MB`;
    }

    function formatTimeAgo(date) {
        const seconds = Math.floor((new Date() - date) / 1000);

        if (seconds < 60) return 'Just now';
        if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
        if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
        if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`;

        return date.toLocaleDateString();
    }

    window.copyLink = function (url) {
        const fullUrl = window.location.origin + url;
        navigator.clipboard.writeText(fullUrl).then(() => {
            alert('Link copied to clipboard!');
        });
    };

    window.refreshGallery = function () {
        loadVideos();
    };

    // ========================================================================
    // Event Listeners
    // ========================================================================

    searchInput.addEventListener('input', filterAndSort);
    sortSelect.addEventListener('change', filterAndSort);

    // ========================================================================
    // Initialize
    // ========================================================================

    loadVideos();

    // Auto-refresh every 30 seconds
    setInterval(loadVideos, 30000);

})();
