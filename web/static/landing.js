// CloudMind — interaksi demo di landing page (murni sisi klien, tanpa server)
(function () {
    'use strict';
    var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // ---------- Data file demo ----------
    var ICONS = {
        archive: ['chip-yellow', '<svg viewBox="0 0 24 24" width="16" height="16" fill="#f9ab00"><path d="M10 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-8l-2-2z"/></svg>'],
        document: ['chip-blue', '<svg viewBox="0 0 24 24" width="16" height="16" fill="#0b57d0"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z"/></svg>'],
        photo: ['chip-purple', '<svg viewBox="0 0 24 24" width="16" height="16" fill="#9334e6"><path d="M21 19V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2zM8.5 13.5l2.5 3.01L14.5 12l4.5 6H5l3.5-4.5z"/></svg>'],
        video: ['chip-red', '<svg viewBox="0 0 24 24" width="16" height="16" fill="#d93025"><path d="M17 10.5V7a1 1 0 0 0-1-1H4a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-3.5l4 4v-11l-4 4z"/></svg>'],
        audio: ['chip-green', '<svg viewBox="0 0 24 24" width="16" height="16" fill="#188038"><path d="M12 3v10.55A4 4 0 1 0 14 17V7h4V3h-6z"/></svg>']
    };
    var files = [
        { name: 'project-praktikum.zip', size: 48, type: 'archive' },
        { name: 'laporan-cloud.pdf', size: 2.1, type: 'document' },
        { name: 'foto-topologi.png', size: 1.4, type: 'photo' },
        { name: 'demo-presentasi.mp4', size: 96, type: 'video' }
    ];
    var CAPACITY = 400; // MB, kapasitas demo
    var rowsEl = document.getElementById('mock-files');
    var fillEl = document.getElementById('storage-fill');
    var usedEl = document.getElementById('storage-used');

    function fmt(n) { return (n >= 100 ? Math.round(n) : Math.round(n * 10) / 10).toString().replace('.', ',') + ' MB'; }
    function typeOf(name) {
        var ext = (name.split('.').pop() || '').toLowerCase();
        if (['zip', 'rar', '7z', 'tar', 'gz'].indexOf(ext) >= 0) return 'archive';
        if (['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg'].indexOf(ext) >= 0) return 'photo';
        if (['mp4', 'mkv', 'mov', 'avi', 'webm'].indexOf(ext) >= 0) return 'video';
        if (['mp3', 'wav', 'ogg', 'm4a'].indexOf(ext) >= 0) return 'audio';
        return 'document';
    }
    function renderFiles(highlight) {
        rowsEl.innerHTML = '';
        files.forEach(function (f) {
            var row = document.createElement('div');
            row.className = 'mock-row' + (highlight === f.name ? ' row-new' : '');
            var ic = ICONS[f.type];
            row.innerHTML = '<span class="chip ' + ic[0] + '">' + ic[1] + '</span>' +
                '<span class="mock-name"></span><span class="mock-size">' + fmt(f.size) + '</span>';
            row.querySelector('.mock-name').textContent = f.name;
            rowsEl.appendChild(row);
        });
        var used = files.reduce(function (a, f) { return a + f.size; }, 0);
        fillEl.style.width = Math.min(96, Math.round(used / CAPACITY * 100)) + '%';
        usedEl.textContent = fmt(used) + ' terpakai';
    }

    // ---------- Toast ----------
    var toastEl = document.getElementById('demo-toast');
    var toastTimer = null;
    function toast(msg) {
        toastEl.textContent = msg;
        toastEl.classList.add('show');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(function () { toastEl.classList.remove('show'); }, 3400);
    }

    // ---------- Demo upload ----------
    function addFile(name, sizeMB) {
        if (files.some(function (f) { return f.name === name; })) { toast('File itu sudah ada di demo ini.'); return; }
        files.unshift({ name: name, size: sizeMB, type: typeOf(name) });
        renderFiles(name);
        toast('Tersimpan di CloudMind: ' + name + ' — sekarang bisa dibuka dari lab mana pun.');
    }
    document.getElementById('mock-add').addEventListener('click', function () {
        document.getElementById('demo-file-input').click();
    });
    document.getElementById('demo-file-input').addEventListener('change', function (e) {
        if (e.target.files && e.target.files[0]) {
            var f = e.target.files[0];
            addFile(f.name, Math.max(0.1, f.size / (1024 * 1024)));
        }
        e.target.value = '';
    });
    document.querySelectorAll('.sample-chip').forEach(function (chip) {
        chip.addEventListener('click', function () {
            addFile(chip.getAttribute('data-name'), parseFloat(chip.getAttribute('data-size')));
        });
    });
    var win = document.querySelector('.mock-window');
    ['dragover', 'dragenter'].forEach(function (ev) {
        win.addEventListener(ev, function (e) { e.preventDefault(); win.classList.add('dragging'); });
    });
    ['dragleave', 'drop'].forEach(function (ev) {
        win.addEventListener(ev, function (e) { e.preventDefault(); win.classList.remove('dragging'); });
    });
    win.addEventListener('drop', function (e) {
        var f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
        if (f) addFile(f.name, Math.max(0.1, f.size / (1024 * 1024)));
    });

    // ---------- Demo chat AI ----------
    var chatBox = document.getElementById('chat-messages');
    var chatForm = document.getElementById('chat-form');
    var chatInput = document.getElementById('chat-input');
    function bubble(text, who) {
        var d = document.createElement('div');
        d.className = 'bubble ' + who;
        d.textContent = text;
        chatBox.appendChild(d);
        chatBox.scrollTop = chatBox.scrollHeight;
        return d;
    }
    function aiAnswer(q) {
        var s = q.toLowerCase();
        var names = function (list) { return list.map(function (f) { return f.name; }).join(', '); };
        if (s.indexOf('terbesar') >= 0) {
            var big = files.slice().sort(function (a, b) { return b.size - a.size; })[0];
            return 'File terbesarmu: ' + big.name + ' (' + fmt(big.size) + ').';
        }
        if (s.indexOf('foto') >= 0 || s.indexOf('gambar') >= 0) {
            var ph = files.filter(function (f) { return f.type === 'photo'; });
            return ph.length ? 'Ada ' + ph.length + ' foto: ' + names(ph) + '.' : 'Belum ada foto di penyimpanan demo ini.';
        }
        if (s.indexOf('project') >= 0 || s.indexOf('proyek') >= 0 || s.indexOf('zip') >= 0) {
            var pr = files.filter(function (f) { return f.name.toLowerCase().indexOf('project') >= 0 || f.type === 'archive'; });
            return pr.length ? 'Ketemu: ' + names(pr) + '. Di aplikasi aslinya, saya siapkan tombol unduhnya untukmu.' : 'Belum ada file project. Coba tambah file contoh di atas.';
        }
        if (s.indexOf('apa saja') >= 0 || s.indexOf('daftar') >= 0 || s.indexOf('punya') >= 0 || s.indexOf('file') >= 0) {
            return 'Kamu punya ' + files.length + ' file: ' + names(files) + '.';
        }
        if (s.indexOf('halo') >= 0 || s.indexOf('hai') >= 0) {
            return 'Halo! Tanya saja soal file-mu, misalnya "file apa saja yang saya punya?"';
        }
        return 'Di versi demo ini saya bisa mencarikan file dari daftar di sebelah. Coba tanya: "carikan file project saya" atau "file terbesar apa?"';
    }
    function ask(q) {
        if (!q.trim()) return;
        bubble(q, 'user');
        var typing = bubble('Mengetik...', 'bot typing');
        setTimeout(function () {
            typing.remove();
            bubble(aiAnswer(q), 'bot');
        }, reduced ? 60 : 750);
    }
    chatForm.addEventListener('submit', function (e) {
        e.preventDefault();
        ask(chatInput.value);
        chatInput.value = '';
    });
    document.querySelectorAll('.suggest-chip').forEach(function (chip) {
        chip.addEventListener('click', function () { ask(chip.textContent); });
    });

    // ---------- Langkah interaktif ----------
    var details = {
        '1': 'Klik "Daftar dengan NPM" di atas — isi NPM, nama, dan password. Akun langsung aktif dan jadi kunci penyimpanan pribadimu.',
        '2': 'Di demo ini: klik "+ Tambah file" pada jendela dashboard, pilih file contoh, atau seret file dari komputermu ke jendela itu.',
        '3': 'File yang masuk daftar akan tetap ada walau kamu pindah komputer — di aplikasi aslinya cukup login dari lab mana pun.',
        '4': 'Dari dashboard, buat kode tautan sekali pakai lalu kirim /tautkan <kode> ke bot. Setelah itu bot dan web melihat file yang sama.'
    };
    var detailEl = document.getElementById('step-detail');
    document.querySelectorAll('.step-card').forEach(function (card) {
        card.addEventListener('click', function () {
            document.querySelectorAll('.step-card').forEach(function (c) { c.classList.remove('active'); });
            card.classList.add('active');
            detailEl.textContent = details[card.getAttribute('data-step')];
            var target = document.querySelector(card.getAttribute('data-target'));
            if (target) {
                target.classList.remove('pulse');
                void target.offsetWidth;
                target.classList.add('pulse');
            }
        });
    });

    // ---------- Animasi masuk + angka statistik ----------
    var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
            if (!en.isIntersecting) return;
            en.target.classList.add('in');
            en.target.querySelectorAll('[data-count]').forEach(runCounter);
            io.unobserve(en.target);
        });
    }, { threshold: 0.18 });
    document.querySelectorAll('.reveal').forEach(function (el) { io.observe(el); });
    function runCounter(el) {
        var end = parseFloat(el.getAttribute('data-count'));
        if (reduced) { el.textContent = end; return; }
        var t0 = null;
        function tick(t) {
            if (!t0) t0 = t;
            var p = Math.min(1, (t - t0) / 900);
            el.textContent = Math.round(end * p);
            if (p < 1) requestAnimationFrame(tick);
        }
        requestAnimationFrame(tick);
    }

    renderFiles(null);
})();
