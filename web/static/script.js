// Explorer State
const explorerState = {
    currentPath: [],
    history: [],
    historyIndex: -1,
    currentFiles: [],
    searchQuery: '',
    selectedFiles: new Set()
};

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    loadStats();
    navigateToRoot();
    setupEventListeners();
    setupDragDrop();
});

// Setup Event Listeners
function setupEventListeners() {
    // Mobile menu toggle
    const menuToggle = document.getElementById('mobile-menu-toggle');
    const sidebar = document.querySelector('.sidebar');
    if (menuToggle && sidebar) {
        const backdrop = document.getElementById('sidebar-backdrop');
        const setMenu = (open) => {
            sidebar.classList.toggle('open', open);
            if (backdrop) backdrop.classList.toggle('show', open);
        };
        menuToggle.addEventListener('click', function() {
            setMenu(!sidebar.classList.contains('open'));
        });
        if (backdrop) backdrop.addEventListener('click', () => setMenu(false));
        
        // Close sidebar on backdrop click
        sidebar.addEventListener('click', function(e) {
            if (e.target === sidebar && sidebar.classList.contains('open')) {
                sidebar.classList.remove('open');
                const b = document.getElementById('sidebar-backdrop');
                if (b) b.classList.remove('show');
            }
        });
        
        // Close sidebar when nav item clicked on mobile
        document.querySelectorAll('.nav-item').forEach(btn => {
            btn.addEventListener('click', function() {
                if (window.innerWidth <= 820) {
                    sidebar.classList.remove('open');
                    const b = document.getElementById('sidebar-backdrop');
                    if (b) b.classList.remove('show');
                }
            });
        });
    }
    
    // Sidebar navigation
    document.querySelectorAll('.nav-item').forEach(btn => {
        btn.addEventListener('click', function() {
            document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            const folder = this.dataset.folder;
            if (folder === 'all') {
                navigateToRoot();
            } else {
                navigateToFolder(folder);
            }
        });
    });

    // Toolbar buttons
    document.getElementById('btn-back').addEventListener('click', navigateBack);
    document.getElementById('btn-forward').addEventListener('click', navigateForward);
    document.getElementById('btn-up').addEventListener('click', navigateUp);
    document.getElementById('btn-refresh').addEventListener('click', refreshCurrentView);

    // Search
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
        searchInput.addEventListener('input', debounce(handleSearch, 500));
    }

    // Select all checkbox
    const selectAllCheckbox = document.getElementById('select-all');
    if (selectAllCheckbox) {
        selectAllCheckbox.addEventListener('change', toggleSelectAll);
    }
}

// Navigation
function navigateToRoot() {
    explorerState.currentPath = [];
    explorerState.selectedFiles.clear();
    updateHistory();
    updateBreadcrumb();
    loadRootFolders();
    updateToolbarButtons();
    updateSelectionToolbar();
}

function navigateToFolder(type, date = null) {
    explorerState.selectedFiles.clear();
    if (date) {
        explorerState.currentPath = [type, date];
    } else {
        explorerState.currentPath = [type];
    }
    updateHistory();
    updateBreadcrumb();
    loadFiles();
    updateToolbarButtons();
    updateSelectionToolbar();
}

function navigateBack() {
    if (explorerState.historyIndex > 0) {
        explorerState.historyIndex--;
        explorerState.currentPath = [...explorerState.history[explorerState.historyIndex]];
        explorerState.selectedFiles.clear();
        updateBreadcrumb();
        refreshCurrentView();
        updateToolbarButtons();
        updateSelectionToolbar();
    }
}

function navigateForward() {
    if (explorerState.historyIndex < explorerState.history.length - 1) {
        explorerState.historyIndex++;
        explorerState.currentPath = [...explorerState.history[explorerState.historyIndex]];
        explorerState.selectedFiles.clear();
        updateBreadcrumb();
        refreshCurrentView();
        updateToolbarButtons();
        updateSelectionToolbar();
    }
}

function navigateUp() {
    if (explorerState.currentPath.length > 0) {
        explorerState.currentPath.pop();
        explorerState.selectedFiles.clear();
        updateHistory();
        updateBreadcrumb();
        refreshCurrentView();
        updateToolbarButtons();
        updateSelectionToolbar();
    }
}

function updateHistory() {
    explorerState.history = explorerState.history.slice(0, explorerState.historyIndex + 1);
    explorerState.history.push([...explorerState.currentPath]);
    explorerState.historyIndex = explorerState.history.length - 1;
}

function updateToolbarButtons() {
    document.getElementById('btn-back').disabled = explorerState.historyIndex <= 0;
    document.getElementById('btn-forward').disabled = explorerState.historyIndex >= explorerState.history.length - 1;
    document.getElementById('btn-up').disabled = explorerState.currentPath.length === 0;
}

function refreshCurrentView() {
    if (explorerState.currentPath.length === 0) {
        loadRootFolders();
    } else {
        loadFiles();
    }
}

// Breadcrumb
function updateBreadcrumb() {
    const breadcrumb = document.getElementById('breadcrumb');
    const typeNames = {
        photo: 'Gambar',
        video: 'Video',
        document: 'Dokumen',
        audio: 'Audio'
    };

    let html = '<span class="breadcrumb-item' + (explorerState.currentPath.length === 0 ? ' active' : '') + '" onclick="navigateToRoot()">File Saya</span>';
    
    explorerState.currentPath.forEach((segment, index) => {
        html += ' <span class="breadcrumb-separator">›</span> ';
        const isLast = index === explorerState.currentPath.length - 1;
        const label = typeNames[segment] || segment;
        if (isLast) {
            html += `<span class="breadcrumb-item active">${label}</span>`;
        } else {
            html += `<span class="breadcrumb-item" onclick="navigateToBreadcrumb(${index})">${label}</span>`;
        }
    });
    
    breadcrumb.innerHTML = html;
}

function navigateToBreadcrumb(index) {
    explorerState.currentPath = explorerState.currentPath.slice(0, index + 1);
    explorerState.selectedFiles.clear();
    updateHistory();
    updateBreadcrumb();
    refreshCurrentView();
    updateToolbarButtons();
    updateSelectionToolbar();
}

// Load Root Folders
async function loadRootFolders() {
    const container = document.getElementById('files-list');
    container.innerHTML = '<div class="loading"><div class="loading-spinner"></div><p>Memuat file...</p></div>';

    try {
        const response = await fetch('/api/stats');
        const stats = await response.json();

        if (!stats.by_type) {
            container.innerHTML = '<div class="empty-state"><div class="empty-state-icon"></div><h3>Belum ada file</h3><p>Unggah file pertama, atau kirim file ke bot CloudMind di Telegram.</p></div>';
            return;
        }

        const folders = [
            { type: 'photo', name: 'Gambar', data: stats.by_type.photo },
            { type: 'video', name: 'Video', data: stats.by_type.video },
            { type: 'document', name: 'Dokumen', data: stats.by_type.document },
            { type: 'audio', name: 'Audio', data: stats.by_type.audio }
        ].filter(f => f.data && f.data.count > 0);

        if (!folders.length) {
            container.innerHTML = '<div class="empty-state"><div class="empty-state-icon"></div><h3>Belum ada file</h3><p>Unggah file pertama, atau kirim file ke bot CloudMind di Telegram.</p></div>';
            return;
        }

        container.innerHTML = folders.map(folder => `
            <div class="file-row folder-row" onclick="navigateToFolder('${folder.type}')">
                <div class="col-select"></div>
                <div class="file-name-col">
                    <span class="file-icon-col t-${folder.type}">${getFileIcon(folder.type)}</span>
                    <span>${folder.name}</span>
                </div>
                <div class="col-type">Folder</div>
                <div class="col-size">${folder.data.size_mb.toFixed(1)} MB</div>
                <div class="col-modified">${folder.data.count} file</div>
                <div class="col-actions"></div>
            </div>
        `).join('');
    } catch (error) {
        container.innerHTML = `<div class="empty-state"><div class="empty-state-icon">Gagal memuat</div><h3>Tidak bisa membuka folder ini</h3><p>${escapeHtml(error.message)}</p></div>`;
    }
}

// Load Files
async function loadFiles() {
    const container = document.getElementById('files-list');
    container.innerHTML = '<div class="loading"><div class="loading-spinner"></div><p>Memuat file...</p></div>';

    try {
        const [type, date] = explorerState.currentPath;
        // API membatasi 20 file per halaman — ambil semua halaman supaya file tidak "hilang"
        let allFiles = [];
        let page = 1;
        let hasMore = true;
        while (hasMore) {
            const params = new URLSearchParams();
            if (type) params.set('type', type);
            if (date) params.set('date', date);
            if (explorerState.searchQuery) params.set('q', explorerState.searchQuery);
            params.set('page', page);
            const response = await fetch(`/api/files?${params.toString()}`);
            const data = await response.json();
            allFiles = allFiles.concat(data.files || []);
            hasMore = !!data.has_more;
            page++;
        }

        if (allFiles.length === 0) {
            const msg = explorerState.searchQuery
                ? `<div class="empty-state"><div class="empty-state-icon">Tidak ketemu</div><h3>Tidak ada file bernama itu</h3><p>Coba kata kunci lain.</p></div>`
                : '<div class="empty-state"><div class="empty-state-icon"></div><h3>Belum ada file di sini</h3><p>Unggah file, atau kirim lewat bot Telegram.</p></div>';
            container.innerHTML = msg;
            explorerState.currentFiles = [];
            return;
        }

        explorerState.currentFiles = allFiles;

        if (explorerState.currentPath.length === 1 && !explorerState.searchQuery) {
            renderDateFolders(allFiles);
        } else {
            renderFileList(allFiles);
        }
    } catch (error) {
        container.innerHTML = `<div class="empty-state"><div class="empty-state-icon">Gagal memuat</div><h3>Tidak bisa membuka folder ini</h3><p>${escapeHtml(error.message)}</p></div>`;
    }
}

// Render Date Folders
function renderDateFolders(files) {
    const container = document.getElementById('files-list');
    const byDate = {};
    
    files.forEach(file => {
        if (!byDate[file.date]) {
            byDate[file.date] = [];
        }
        byDate[file.date].push(file);
    });

    const dates = Object.keys(byDate).sort().reverse();
    const type = explorerState.currentPath[0];

    container.innerHTML = dates.map(date => {
        const dateFiles = byDate[date];
        const totalSize = dateFiles.reduce((sum, f) => sum + f.size_mb, 0);
        return `
            <div class="file-row folder-row" onclick="navigateToFolder('${type}', '${date}')">
                <div class="col-select"></div>
                <div class="file-name-col">
                    <span class="file-icon-col t-folder">${getFileIcon('folder')}</span>
                    <span>${formatDate(date)}</span>
                </div>
                <div class="col-type">Folder tanggal</div>
                <div class="col-size">${totalSize.toFixed(1)} MB</div>
                <div class="col-modified">${dateFiles.length} file</div>
                <div class="col-actions"></div>
            </div>
        `;
    }).join('');
}

// Render File List
function renderFileList(files) {
    const container = document.getElementById('files-list');
    
    container.innerHTML = files.map(file => {
        const icon = getFileIcon(file.type);
        const typeLabel = getTypeLabel(file.type);
        const safeFilename = escapeHtml(file.filename);
        const isSelected = explorerState.selectedFiles.has(file.id);
        
        return `
            <div class="file-row ${isSelected ? 'selected' : ''}" data-file-id="${file.id}">
                <div class="col-select">
                    <input type="checkbox" class="select-checkbox file-checkbox" ${isSelected ? 'checked' : ''} 
                           onchange="toggleFileSelection(${file.id}, this.checked)">
                </div>
                <div class="file-name-col">
                    <span class="file-icon-col t-${file.type}">${icon}</span>
                    <span title="${safeFilename}">${truncate(safeFilename, 50)}</span>
                </div>
                <div class="col-type">${typeLabel}</div>
                <div class="col-size">${file.size_mb.toFixed(2)} MB</div>
                <div class="col-modified">${formatDate(file.date)}</div>
                <div class="col-actions file-actions-col">
                    <button class="btn-action" onclick="downloadFile(${file.id}, '${escapeHtml(file.filename).replace(/'/g, "\\'")}')">Unduh</button>
                    <button class="btn-action btn-delete" onclick="deleteFile(${file.id}, '${escapeHtml(file.filename).replace(/'/g, "\\'")}')">Hapus</button>
                </div>
            </div>
        `;
    }).join('');
}

// Selection Management
function toggleFileSelection(fileId, checked) {
    if (checked) {
        explorerState.selectedFiles.add(fileId);
    } else {
        explorerState.selectedFiles.delete(fileId);
    }
    updateSelectionToolbar();
}

function toggleSelectAll(e) {
    if (e.target.checked) {
        explorerState.currentFiles.forEach(f => explorerState.selectedFiles.add(f.id));
        document.querySelectorAll('.file-checkbox').forEach(cb => cb.checked = true);
    } else {
        explorerState.selectedFiles.clear();
        document.querySelectorAll('.file-checkbox').forEach(cb => cb.checked = false);
    }
    updateSelectionToolbar();
}

function clearSelection() {
    explorerState.selectedFiles.clear();
    document.querySelectorAll('.file-checkbox').forEach(cb => cb.checked = false);
    document.getElementById('select-all').checked = false;
    updateSelectionToolbar();
}

function updateSelectionToolbar() {
    const toolbar = document.getElementById('selection-toolbar');
    const count = explorerState.selectedFiles.size;
    
    if (count > 0) {
        toolbar.style.display = 'flex';
        document.getElementById('selection-count').textContent = `${count} file dipilih`;
        
        // Update row highlighting
        document.querySelectorAll('.file-row').forEach(row => {
            const fileId = parseInt(row.dataset.fileId);
            if (fileId && explorerState.selectedFiles.has(fileId)) {
                row.classList.add('selected');
            } else {
                row.classList.remove('selected');
            }
        });
    } else {
        toolbar.style.display = 'none';
    }
}

// Bulk Actions
function downloadSelected() {
    if (explorerState.selectedFiles.size === 0) return;
    
    explorerState.selectedFiles.forEach(fileId => {
        const file = explorerState.currentFiles.find(f => f.id === fileId);
        if (file) {
            downloadFile(fileId, file.filename);
        }
    });
}

async function deleteSelected() {
    if (explorerState.selectedFiles.size === 0) return;
    
    if (!confirm(`Hapus ${explorerState.selectedFiles.size} file? Tindakan ini tidak bisa dibatalkan.`)) {
        return;
    }

    let deleted = 0;
    let failed = 0;

    for (const fileId of explorerState.selectedFiles) {
        try {
            const response = await fetch(`/api/files/${fileId}`, { 
                method: 'DELETE',
                credentials: 'include'
            });
            if (response.ok) {
                deleted++;
            } else {
                failed++;
            }
        } catch (error) {
            failed++;
        }
    }

    alert(`${deleted} file terhapus` + (failed > 0 ? ` (${failed} gagal)` : ''));
    explorerState.selectedFiles.clear();
    loadStats();
    refreshCurrentView();
    updateSelectionToolbar();
}

function moveSelected() {
    alert('Fitur pindah belum tersedia');
}

function renameSelected() {
    if (explorerState.selectedFiles.size !== 1) {
        alert('Pilih tepat satu file untuk diganti namanya');
        return;
    }
    alert('Fitur ganti nama belum tersedia');
}

// Load Stats
async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const stats = await response.json();

        const setText = (id, value) => { const el = document.getElementById(id); if (el) el.textContent = value; };
        setText('stat-files', stats.total_files || 0);
        setText('stat-size', (stats.total_size_mb || 0).toFixed(1) + ' MB');
        setText('stat-photos', stats.by_type?.photo?.count || 0);
        setText('stat-videos', stats.by_type?.video?.count || 0);
        setText('stat-documents', stats.by_type?.document?.count || 0);
        setText('stat-audio', stats.by_type?.audio?.count || 0);

        const usedMB = stats.total_size_mb || 0;
        const quotaMB = stats.quota_mb || 1024;
        const percent = Math.min((usedMB / quotaMB) * 100, 100);

        document.getElementById('storage-fill').style.width = percent + '%';
        setText('storage-percent', percent.toFixed(0) + '%');
        const bar = document.getElementById('storage-bar');
        if (bar) bar.setAttribute('aria-valuenow', percent.toFixed(0));
        setText('storage-used', usedMB.toFixed(1) + ' MB');
        setText('storage-quota', quotaMB + ' MB');
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

// Search
function handleSearch(e) {
    explorerState.searchQuery = e.target.value.trim();
    if (explorerState.searchQuery) {
        loadFiles();
    } else {
        refreshCurrentView();
    }
}

// File Actions
function downloadFile(fileId, filename) {
    window.location.href = `/api/files/${fileId}/download`;
}

async function deleteFile(fileId, filename) {
    if (!confirm(`Hapus "${filename}"?\n\nTindakan ini tidak bisa dibatalkan.`)) {
        return;
    }

    try {
        const response = await fetch(`/api/files/${fileId}`, { 
            method: 'DELETE',
            credentials: 'include'
        });
        const result = await response.json();

        if (!response.ok) throw new Error(result.error || 'Gagal menghapus file');

        alert(`"${filename}" sudah dihapus`);
        loadStats();
        refreshCurrentView();
    } catch (error) {
        alert(error.message);
    }
}

// Upload Modal
function openUploadModal() {
    document.getElementById('upload-modal').style.display = 'flex';
}

function closeUploadModal() {
    document.getElementById('upload-modal').style.display = 'none';
}

// Drag & Drop Upload
function setupDragDrop() {
    const main = document.querySelector('.explorer-main');
    const uploadZone = document.getElementById('upload-zone');
    let dragCounter = 0;

    main.addEventListener('dragenter', (e) => {
        e.preventDefault();
        dragCounter++;
        if (dragCounter === 1) {
            uploadZone.style.display = 'flex';
        }
    });

    main.addEventListener('dragleave', (e) => {
        e.preventDefault();
        dragCounter--;
        if (dragCounter === 0) {
            uploadZone.style.display = 'none';
        }
    });

    main.addEventListener('dragover', (e) => {
        e.preventDefault();
    });

    main.addEventListener('drop', async (e) => {
        e.preventDefault();
        dragCounter = 0;
        uploadZone.style.display = 'none';

        const files = e.dataTransfer.files;
        if (files.length > 0) {
            await uploadFiles(files);
        }
    });

    // Upload form
    const uploadForm = document.getElementById('upload-form');
    const fileInput = document.getElementById('file-input');
    const uploadArea = document.getElementById('upload-area');

    uploadArea.addEventListener('click', () => fileInput.click());
    uploadArea.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileInput.click(); }
    });
    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            showFilePreview(fileInput.files);
        }
    });
    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (fileInput.files.length > 0) {
            await uploadFiles(fileInput.files);
        }
    });
}

function showFilePreview(files) {
    const preview = document.getElementById('file-preview');
    const button = document.getElementById('upload-btn');
    
    const totalSize = Array.from(files).reduce((sum, f) => sum + f.size, 0);
    const totalMB = (totalSize / 1024 / 1024).toFixed(2);
    
    preview.textContent = `${files.length} file dipilih (${totalMB} MB)`;
    preview.style.display = 'block';
    button.style.display = 'inline-block';
}

async function uploadFiles(files) {
    showProgressModal();
    
    let success = 0;
    let fail = 0;
    let totalSize = Array.from(files).reduce((sum, f) => sum + f.size, 0);

    for (let i = 0; i < files.length; i++) {
        const file = files[i];
        const data = new FormData();
        data.append('file', file);
        
        try {
            const xhr = new XMLHttpRequest();
            
            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable) {
                    const currentPercent = Math.round((e.loaded / e.total) * 100);
                    updateProgressModal(currentPercent, i + 1, files.length, file.name);
                }
            });
            
            await new Promise((resolve, reject) => {
                xhr.addEventListener('load', () => {
                    if (xhr.status === 200) {
                        success++;
                        resolve();
                    } else {
                        fail++;
                        resolve();
                    }
                });
                xhr.addEventListener('error', () => {
                    fail++;
                    resolve();
                });
                xhr.open('POST', '/api/files/upload');
                xhr.send(data);
            });

            const fileProgress = ((i + 1) / files.length) * 100;
            updateProgressModal(fileProgress, i + 1, files.length, file.name);
            
        } catch (error) {
            fail++;
        }
    }

    closeProgressModal();
    
    const status = document.getElementById('upload-status');
    status.className = success > 0 ? 'upload-status success' : 'upload-status error';
    status.textContent = `${success} file terunggah` + (fail > 0 ? ` (${fail} gagal)` : '');

    document.getElementById('upload-btn').disabled = false;
    document.getElementById('upload-btn').textContent = 'Unggah Sekarang';
    document.getElementById('file-preview').style.display = 'none';
    document.getElementById('upload-btn').style.display = 'none';
    document.getElementById('file-input').value = '';

    loadStats();
    refreshCurrentView();
    
    setTimeout(closeUploadModal, 2000);
}

// Utilities
const FILE_ICONS = {
    photo: '<svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true"><path d="M21 19V5c0-1.1-.9-2-2-2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2zM8.5 13.5l2.5 3.01L14.5 12l4.5 6H5l3.5-4.5z"/></svg>',
    video: '<svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true"><path d="M17 10.5V7c0-.55-.45-1-1-1H4c-.55 0-1 .45-1 1v10c0 .55.45 1 1 1h12c.55 0 1-.45 1-1v-3.5l4 4v-11l-4 4z"/></svg>',
    document: '<svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true"><path d="M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z"/></svg>',
    audio: '<svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true"><path d="M12 3v10.55c-.59-.34-1.27-.55-2-.55-2.21 0-4 1.79-4 4s1.79 4 4 4 4-1.79 4-4V7h4V3h-6z"/></svg>',
    folder: '<svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true"><path d="M10 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2h-8l-2-2z"/></svg>'
};
function getFileIcon(type) {
    return FILE_ICONS[type] || FILE_ICONS.document;
}

function getTypeLabel(type) {
    const labels = { photo: 'Gambar', video: 'Video', document: 'Dokumen', audio: 'Audio' };
    return labels[type] || 'File';
}

function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('id-ID', { year: 'numeric', month: 'short', day: 'numeric' });
}

function escapeHtml(text) {
    const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
    return text.replace(/[&<>"']/g, m => map[m]);
}

function truncate(str, len) {
    return str.length > len ? str.substring(0, len - 3) + '...' : str;
}

function debounce(func, wait) {
    let timeout;
    return function(...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

// Progress Modal — memakai modal yang sudah ada di index.html
function showProgressModal() {
    document.getElementById('progress-modal').style.display = 'flex';
}

function updateProgressModal(percent, fileNum, totalFiles, filename) {
    const fill = document.getElementById('progress-fill');
    const pct = document.getElementById('progress-percentage');
    const name = document.getElementById('progress-file-name');
    const status = document.getElementById('progress-status');
    if (fill) fill.style.width = percent + '%';
    if (pct) pct.textContent = Math.round(percent) + '%';
    if (name) name.textContent = filename;
    if (status) status.textContent = `Mengunggah ${fileNum} dari ${totalFiles} file...`;
}

function closeProgressModal() {
    document.getElementById('progress-modal').style.display = 'none';
}

// Auto-refresh stats
setInterval(loadStats, 10000);


// ---------- AI Assistant (web) ----------
function aiBubble(text, who) {
    var box = document.getElementById('ai-messages');
    var div = document.createElement('div');
    div.className = 'ai-msg ' + who;
    div.textContent = text;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
    return div;
}

async function sendAiMessage(ev) {
    ev.preventDefault();
    var input = document.getElementById('ai-input');
    var btn = document.getElementById('ai-send');
    var text = input.value.trim();
    if (!text) return false;
    aiBubble(text, 'user');
    input.value = '';
    btn.disabled = true;
    var wait = aiBubble('Mengetik...', 'bot');
    try {
        var res = await fetch('/api/ai/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text })
        });
        var data = await res.json();
        if (!res.ok) {
            wait.textContent = data.error || 'AI Assistant tidak tersedia.';
        } else {
            wait.textContent = data.reply || 'Baik.';
            (data.actions || []).forEach(function (a) {
                if (a.type === 'download') {
                    var box = document.getElementById('ai-messages');
                    var link = document.createElement('a');
                    link.className = 'ai-action';
                    link.href = a.url;
                    link.textContent = 'Unduh ' + a.filename;
                    box.appendChild(link);
                    box.scrollTop = box.scrollHeight;
                }
            });
        }
    } catch (e) {
        wait.textContent = 'AI Assistant tidak terjangkau.';
    }
    btn.disabled = false;
    return false;
}
