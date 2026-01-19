// ============================================================================
// Text-to-Video Page Logic
// ============================================================================

(function () {
    'use strict';

    // DOM Elements
    const form = document.getElementById('generation-form');
    const promptInput = document.getElementById('prompt');
    const charCount = document.getElementById('char-count');
    const resolutionSelect = document.getElementById('resolution');
    const numFramesInput = document.getElementById('num-frames');
    const framesValue = document.getElementById('frames-value');
    const stepsInput = document.getElementById('steps');
    const stepsValue = document.getElementById('steps-value');
    const guidanceInput = document.getElementById('guidance-scale');
    const guidanceValue = document.getElementById('guidance-value');
    const seedInput = document.getElementById('seed');
    const randomSeedBtn = document.getElementById('random-seed');
    const generateBtn = document.getElementById('generate-btn');
    const newGenerationBtn = document.getElementById('new-generation-btn');

    let currentJobId = null;

    // ========================================================================
    // Event Listeners
    // ========================================================================

    // Character count
    promptInput.addEventListener('input', () => {
        charCount.textContent = `${promptInput.value.length} characters`;
    });

    // Frame count slider
    numFramesInput.addEventListener('input', () => {
        let frames = parseInt(numFramesInput.value);
        frames = window.LTXVideo.adjustFrameCount(frames);
        numFramesInput.value = frames;
        const seconds = (frames / 25).toFixed(1);
        framesValue.innerHTML = `${frames} <span class="text-muted" style="font-weight: normal;">(~${seconds}s @ 25 FPS)</span>`;
    });

    // Steps slider
    stepsInput.addEventListener('input', () => {
        stepsValue.textContent = stepsInput.value;
    });

    // Guidance scale slider
    guidanceInput.addEventListener('input', () => {
        guidanceValue.textContent = parseFloat(guidanceInput.value).toFixed(1);
    });

    // Random seed button
    randomSeedBtn.addEventListener('click', () => {
        seedInput.value = Math.floor(Math.random() * 2147483647);
    });

    // New generation button
    if (newGenerationBtn) {
        newGenerationBtn.addEventListener('click', () => {
            document.getElementById('video-preview').classList.add('hidden');
            document.getElementById('job-status').classList.add('hidden');
            currentJobId = null;
            form.scrollIntoView({ behavior: 'smooth' });
        });
    }

    // Form submission
    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        // Get form values
        const prompt = promptInput.value.trim();
        const resolution = resolutionSelect.value;
        const dimensions = window.LTXVideo.getResolutionDimensions(resolution);
        const numFrames = parseInt(numFramesInput.value);
        const steps = parseInt(stepsInput.value);
        const guidanceScale = parseFloat(guidanceInput.value);
        const seed = seedInput.value ? parseInt(seedInput.value) : null;

        // Validate
        if (!prompt) {
            window.LTXVideo.showError('Please enter a prompt');
            return;
        }

        if (!window.LTXVideo.validateFrameCount(numFrames)) {
            window.LTXVideo.showError('Invalid frame count. Must be 8n+1 (e.g., 9, 17, 25, 33, ...)');
            return;
        }

        // Prepare request
        const requestData = {
            prompt: prompt,
            width: dimensions.width,
            height: dimensions.height,
            num_frames: numFrames,
            frame_rate: 25,
            steps: steps,
            guidance_scale: guidanceScale,
            seed: seed
        };

        // Submit job
        try {
            window.LTXVideo.setButtonLoading(generateBtn, true);

            const response = await fetch('/api/generate/text-to-video', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(requestData)
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to submit job');
            }

            const result = await response.json();
            currentJobId = result.job_id;

            console.log('Job submitted:', result);
            window.LTXVideo.showSuccess(result.message);

            // Unblock button immediately so user can submit more jobs
            window.LTXVideo.setButtonLoading(generateBtn, false);

            // Start polling for job status
            window.LTXVideo.pollJobStatus(
                currentJobId,
                // On update
                (job) => {
                    window.LTXVideo.showJobStatus(job);
                },
                // On complete
                (job, error) => {
                    if (error) {
                        window.LTXVideo.showError(error);
                        return;
                    }

                    if (job && job.output_path) {
                        window.LTXVideo.showVideoPreview(job.output_path);
                        window.LTXVideo.showSuccess('Video generated successfully!');
                    }
                }
            );

        } catch (error) {
            window.LTXVideo.setButtonLoading(generateBtn, false);
            window.LTXVideo.showError(error.message);
            console.error('Error:', error);
        }
    });

    // Initialize
    numFramesInput.dispatchEvent(new Event('input'));
    stepsInput.dispatchEvent(new Event('input'));
    guidanceInput.dispatchEvent(new Event('input'));

})();
