// ============================================================================
// Image-to-Video Page Logic
// ============================================================================

(function () {
    'use strict';

    // DOM Elements
    const form = document.getElementById('generation-form');
    const uploadArea = document.getElementById('upload-area');
    const imageInput = document.getElementById('image-input');
    const browseBtn = document.getElementById('browse-btn');
    const imagePreview = document.getElementById('image-preview');
    const previewImg = document.getElementById('preview-img');
    const removeImageBtn = document.getElementById('remove-image');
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
    let selectedFile = null;

    // ========================================================================
    // Image Upload Handlers
    // ========================================================================

    // Browse button
    browseBtn.addEventListener('click', () => {
        imageInput.click();
    });

    // Upload area click
    uploadArea.addEventListener('click', (e) => {
        if (e.target === uploadArea || e.target.closest('#upload-area')) {
            imageInput.click();
        }
    });

    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');

        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });

    // File input change
    imageInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });

    // Remove image button
    removeImageBtn.addEventListener('click', () => {
        selectedFile = null;
        imageInput.value = '';
        uploadArea.classList.remove('hidden');
        imagePreview.classList.add('hidden');
    });

    function handleFileSelect(file) {
        // Validate file type
        if (!file.type.startsWith('image/')) {
            window.LTXVideo.showError('Please select an image file');
            return;
        }

        // Validate file size (max 10MB)
        if (file.size > 10 * 1024 * 1024) {
            window.LTXVideo.showError('Image file too large. Maximum size is 10MB');
            return;
        }

        selectedFile = file;

        // Show preview
        const reader = new FileReader();
        reader.onload = (e) => {
            previewImg.src = e.target.result;
            uploadArea.classList.add('hidden');
            imagePreview.classList.remove('hidden');
        };
        reader.readAsDataURL(file);
    }

    // ========================================================================
    // Form Handlers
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

        // Validate image
        if (!selectedFile) {
            window.LTXVideo.showError('Please upload an image');
            return;
        }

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

        // Prepare form data
        const formData = new FormData();
        formData.append('image', selectedFile);
        formData.append('prompt', prompt);
        formData.append('width', dimensions.width);
        formData.append('height', dimensions.height);
        formData.append('num_frames', numFrames);
        formData.append('frame_rate', 25);
        formData.append('steps', steps);
        formData.append('guidance_scale', guidanceScale);
        if (seed !== null) {
            formData.append('seed', seed);
        }

        // Submit job
        try {
            window.LTXVideo.setButtonLoading(generateBtn, true);

            const response = await fetch('/api/generate/image-to-video', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to submit job');
            }

            const result = await response.json();
            currentJobId = result.job_id;

            console.log('Job submitted:', result);
            window.LTXVideo.showSuccess(result.message);

            // Start polling for job status
            window.LTXVideo.pollJobStatus(
                currentJobId,
                // On update
                (job) => {
                    window.LTXVideo.showJobStatus(job);
                },
                // On complete
                (job, error) => {
                    window.LTXVideo.setButtonLoading(generateBtn, false);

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
