// ============================================================================
// LTX-Video Web Interface - Shared JavaScript Functions
// ============================================================================

// API Base URL
const API_BASE = '';

// ============================================================================
// API Functions
// ============================================================================

async function updateGPUStatus() {
    try {
        const response = await fetch(`${API_BASE}/api/queue/status`);
        const data = await response.json();

        // Update GPU cards
        const gpuContainer = document.getElementById('gpu-status');
        if (gpuContainer) {
            gpuContainer.innerHTML = data.gpus.map(gpu => `
                <div style="padding: 0.75rem; background: var(--bg-secondary); border-radius: var(--radius-sm); margin-bottom: 0.5rem;">
                    <div class="flex justify-between items-center mb-1">
                        <strong style="font-size: 0.875rem;">GPU ${gpu.gpu_id}</strong>
                        <span class="badge ${gpu.status === 'free' ? 'badge-success' : 'badge-warning'}" style="font-size: 0.75rem;">
                            ${gpu.status === 'free' ? '🟢' : '🔴'} ${gpu.status}
                        </span>
                    </div>
                    <div style="font-size: 0.75rem; color: var(--text-muted);">
                        <div>Mem: ${gpu.memory_percent.toFixed(1)}%</div>
                        ${gpu.current_job ? `<div class="mt-1">Job: ${gpu.current_job}</div>` : ''}
                    </div>
                </div>
            `).join('');
        }

        // Update queue stats
        const queueLength = document.getElementById('queue-length');
        const runningJobs = document.getElementById('running-jobs');
        const completedJobs = document.getElementById('completed-jobs');

        if (queueLength) queueLength.textContent = data.queue_length;
        if (runningJobs) runningJobs.textContent = data.running_jobs;
        if (completedJobs) completedJobs.textContent = data.completed_jobs;

    } catch (error) {
        console.error('Error updating GPU status:', error);
    }
}

async function checkJobStatus(jobId) {
    try {
        const response = await fetch(`${API_BASE}/api/job/${jobId}`);
        if (!response.ok) {
            throw new Error('Failed to fetch job status');
        }
        return await response.json();
    } catch (error) {
        console.error('Error checking job status:', error);
        return null;
    }
}

// ============================================================================
// UI Helper Functions
// ============================================================================

function showJobStatus(job) {
    const statusCard = document.getElementById('job-status');
    const statusContent = document.getElementById('job-status-content');

    if (!statusCard || !statusContent) return;

    statusCard.classList.remove('hidden');

    let statusBadge = '';
    let statusIcon = '';

    switch (job.status) {
        case 'queued':
            statusBadge = 'badge-warning';
            statusIcon = '⏳';
            break;
        case 'running':
            statusBadge = 'badge-info';
            statusIcon = '⚡';
            break;
        case 'completed':
            statusBadge = 'badge-success';
            statusIcon = '✅';
            break;
        case 'failed':
            statusBadge = 'badge-error';
            statusIcon = '❌';
            break;
    }

    statusContent.innerHTML = `
        <div class="flex justify-between items-center mb-1">
            <span class="text-muted" style="font-size: 0.875rem;">Status:</span>
            <span class="badge ${statusBadge}">
                ${statusIcon} ${job.status}
            </span>
        </div>
        ${job.queue_position ? `
            <div class="flex justify-between mb-1" style="font-size: 0.875rem;">
                <span class="text-muted">Queue Position:</span>
                <strong>${job.queue_position}</strong>
            </div>
        ` : ''}
        ${job.gpu_id !== null ? `
            <div class="flex justify-between mb-1" style="font-size: 0.875rem;">
                <span class="text-muted">GPU:</span>
                <strong>GPU ${job.gpu_id}</strong>
            </div>
        ` : ''}
        <div style="margin-top: 1rem; padding-top: 1rem; border-top: 1px solid rgba(255,255,255,0.1); font-size: 0.75rem; color: var(--text-muted);">
            <div>Job ID: ${job.job_id.substring(0, 8)}...</div>
        </div>
    `;
}

function showVideoPreview(videoPath) {
    const previewCard = document.getElementById('video-preview');
    const videoPlayer = document.getElementById('video-player');
    const downloadBtn = document.getElementById('download-btn');

    if (!previewCard || !videoPlayer || !downloadBtn) return;

    previewCard.classList.remove('hidden');
    videoPlayer.src = videoPath;
    downloadBtn.href = videoPath;

    // Scroll to video
    previewCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function setButtonLoading(button, loading) {
    if (loading) {
        button.disabled = true;
        button.classList.add('btn-loading');
        button.dataset.originalText = button.textContent;
        button.textContent = 'Generating...';
    } else {
        button.disabled = false;
        button.classList.remove('btn-loading');
        if (button.dataset.originalText) {
            button.textContent = button.dataset.originalText;
        }
    }
}

function showError(message) {
    alert(`Error: ${message}`);
}

function showSuccess(message) {
    // You can implement a toast notification here
    console.log('Success:', message);
}

// ============================================================================
// Form Helpers
// ============================================================================

function getResolutionDimensions(resolution) {
    const resolutions = {
        '480p': { width: 704, height: 480 },
        '720p': { width: 1280, height: 720 },
        '1080p': { width: 1920, height: 1080 }
    };
    return resolutions[resolution] || resolutions['480p'];
}

function validateFrameCount(frames) {
    // Must be 8n + 1
    return (frames - 1) % 8 === 0;
}

function adjustFrameCount(frames) {
    // Adjust to nearest valid frame count (8n + 1)
    const n = Math.round((frames - 1) / 8);
    return Math.max(9, n * 8 + 1);
}

// ============================================================================
// Polling Function
// ============================================================================

async function pollJobStatus(jobId, onUpdate, onComplete) {
    const pollInterval = 2000; // 2 seconds
    let attempts = 0;
    const maxAttempts = 600; // 20 minutes max

    const poll = async () => {
        attempts++;

        if (attempts > maxAttempts) {
            onComplete(null, 'Polling timeout');
            return;
        }

        const job = await checkJobStatus(jobId);

        if (!job) {
            setTimeout(poll, pollInterval);
            return;
        }

        // Update UI
        if (onUpdate) {
            onUpdate(job);
        }

        // Check if job is complete
        if (job.status === 'completed') {
            onComplete(job, null);
        } else if (job.status === 'failed') {
            onComplete(null, job.error_message || 'Generation failed');
        } else {
            // Continue polling
            setTimeout(poll, pollInterval);
        }
    };

    poll();
}

// ============================================================================
// Initialize
// ============================================================================

// Update GPU status every 3 seconds
setInterval(updateGPUStatus, 3000);
updateGPUStatus();

// Export functions for use in other scripts
window.LTXVideo = {
    updateGPUStatus,
    checkJobStatus,
    showJobStatus,
    showVideoPreview,
    setButtonLoading,
    showError,
    showSuccess,
    getResolutionDimensions,
    validateFrameCount,
    adjustFrameCount,
    pollJobStatus
};
