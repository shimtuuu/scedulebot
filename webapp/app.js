// Telegram Web App API (with safe fallback for non-Telegram environments)
const tg = (window.Telegram && window.Telegram.WebApp) ? window.Telegram.WebApp : {
    initData: '',
    initDataUnsafe: {},
    version: 'unknown',
    themeParams: {},
    ready: () => {},
    expand: () => {},
    setHeaderColor: () => {},
    setBackgroundColor: () => {},
    sendData: null,
    close: () => {},
    MainButton: {
        setText: () => {},
        onClick: () => {},
        show: () => {},
        hide: () => {}
    },
    BackButton: {
        onClick: () => {},
        show: () => {},
        hide: () => {}
    },
    HapticFeedback: {
        impactOccurred: () => {},
        notificationOccurred: () => {}
    }
};

// Debug info
console.log('=== WebApp Debug ===');
console.log('tg object exists:', !!tg);
console.log('tg.initData:', tg.initData);
console.log('tg.initDataUnsafe:', tg.initDataUnsafe);
console.log('tg.version:', tg.version);
console.log('tg.sendData exists:', typeof tg.sendData === 'function');
console.log('===================');

// Initialize Telegram Mini App
tg.ready();
tg.expand();

// Set header color
tg.setHeaderColor(tg.themeParams.secondary_bg_color || '#f5f5f5');
tg.setBackgroundColor(tg.themeParams.secondary_bg_color || '#f5f5f5');

// State
let groups = window.GROUPS_DATA || [];
let selectedGroup = null;
let toastTimeout = null;

// Show toast notification
function showToast(message) {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.classList.add('show');
    
    // Clear previous timeout if exists
    if (toastTimeout) {
        clearTimeout(toastTimeout);
    }
    
    // Hide after 2 seconds
    toastTimeout = setTimeout(() => {
        toast.classList.remove('show');
    }, 2000);
}

// DOM Elements
const container = document.getElementById('groupsContainer');
const searchInput = document.getElementById('searchInput');
const selectedInfo = document.getElementById('selectedInfo');
const selectedGroupEl = document.getElementById('selectedGroup');
const confirmBtn = document.getElementById('confirmBtn');

// Load groups from JSON (fallback if PHP didn't render them)
async function loadGroups() {
    // If groups already loaded from PHP, just attach handlers
    if (groups && groups.length > 0) {
        attachGroupHandlers();
        return;
    }
    
    // Fallback: load from JSON
    try {
        const response = await fetch('groups.json');
        if (!response.ok) {
            throw new Error('Failed to load groups');
        }
        groups = await response.json();
        renderGroups(groups);
    } catch (error) {
        console.error('Error loading groups:', error);
        container.innerHTML = '<div class="no-results">⚠️ Ошибка загрузки групп</div>';
    }
}

// Attach click handlers to existing buttons (for PHP-rendered HTML)
function attachGroupHandlers() {
    document.querySelectorAll('.group-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const key = btn.dataset.key;
            const title = btn.textContent.trim();
            selectGroup({ key, title }, btn);
        });
    });
}

// Render groups with letter sections (for dynamic loading)
function renderGroups(groupsToRender) {
    if (groupsToRender.length === 0) {
        container.innerHTML = '<div class="no-results">Группы не найдены</div>';
        return;
    }

    // Group by first letter
    const grouped = {};
    groupsToRender.forEach(group => {
        const firstLetter = group.title.charAt(0).toUpperCase();
        if (!grouped[firstLetter]) {
            grouped[firstLetter] = [];
        }
        grouped[firstLetter].push(group);
    });

    // Sort letters
    const letters = Object.keys(grouped).sort();

    container.innerHTML = '';
    
    letters.forEach(letter => {
        // Letter header
        const section = document.createElement('div');
        section.className = 'letter-section';
        section.innerHTML = `<div class="letter-header">${letter}</div>`;
        container.appendChild(section);

        // Group buttons
        grouped[letter].forEach(group => {
            const btn = createGroupButton(group);
            container.appendChild(btn);
        });
    });
}

// Create group button element
function createGroupButton(group) {
    const btn = document.createElement('button');
    btn.className = 'group-btn';
    btn.textContent = group.title;
    btn.dataset.key = group.key;
    btn.onclick = () => selectGroup(group, btn);
    return btn;
}

// Select group
function selectGroup(group, btnElement) {
    // Remove active class from all buttons
    document.querySelectorAll('.group-btn').forEach(btn => {
        btn.classList.remove('active');
    });

    // Add active class to selected
    btnElement.classList.add('active');

    // Update state
    selectedGroup = group;

    // Update UI
    selectedGroupEl.textContent = group.title;
    selectedInfo.style.display = 'block';
    confirmBtn.style.display = 'block';

    // Show toast notification
    showToast(`✅ Вы выбрали группу: ${group.title}`);

    // Haptic feedback
    if (tg.HapticFeedback) {
        tg.HapticFeedback.impactOccurred('light');
    }

    // Auto-send data to bot after short delay
    setTimeout(() => {
        confirmSelection();
    }, 800);
}

// Confirm selection
function confirmSelection() {
    if (!selectedGroup) {
        console.warn('No group selected');
        return;
    }

    // Haptic feedback
    if (tg.HapticFeedback) {
        tg.HapticFeedback.notificationOccurred('success');
    }

    console.log('Preparing to send data to bot:', selectedGroup);
    
    // Send data to bot
    const data = {
        type: 'set_group',
        group_key: selectedGroup.key,
        group_title: selectedGroup.title
    };

    const jsonData = JSON.stringify(data);
    console.log('Sending data:', jsonData);

    try {
        if (typeof tg.sendData === 'function') {
            tg.sendData(jsonData);
            console.log('Data sent successfully');
            showToast('✅ Группа отправлена боту!');
        } else {
            console.error('tg.sendData is not available');
            showToast('⚠️ Ошибка: sendData недоступен');
            return;
        }
    } catch (error) {
        console.error('Error sending data:', error);
        showToast('⚠️ Ошибка отправки данных');
        return;
    }

    // Close mini app after delay to ensure data is sent
    setTimeout(() => {
        console.log('Closing mini app');
        tg.close();
    }, 800);
}

// Filter groups by search
function filterGroups(query) {
    const normalizedQuery = query.toLowerCase().trim();
    
    if (!normalizedQuery) {
        // Show all groups
        document.querySelectorAll('.group-btn').forEach(btn => {
            btn.style.display = '';
        });
        document.querySelectorAll('.letter-section').forEach(section => {
            section.style.display = '';
        });
        return;
    }

    // Filter buttons
    document.querySelectorAll('.group-btn').forEach(btn => {
        const key = btn.dataset.key.toLowerCase();
        const title = btn.textContent.toLowerCase();
        if (key.includes(normalizedQuery) || title.includes(normalizedQuery)) {
            btn.style.display = '';
        } else {
            btn.style.display = 'none';
        }
    });

    // Hide empty letter sections
    document.querySelectorAll('.letter-section').forEach(section => {
        const nextButtons = [];
        let sibling = section.nextElementSibling;
        while (sibling && !sibling.classList.contains('letter-section')) {
            if (sibling.classList.contains('group-btn')) {
                nextButtons.push(sibling);
            }
            sibling = sibling.nextElementSibling;
        }
        
        const hasVisible = nextButtons.some(btn => btn.style.display !== 'none');
        section.style.display = hasVisible ? '' : 'none';
    });
}

// Event listeners
searchInput.addEventListener('input', (e) => {
    filterGroups(e.target.value);
});

confirmBtn.addEventListener('click', confirmSelection);

// Handle back button
if (tg.BackButton) {
    tg.BackButton.onClick(() => {
        tg.close();
    });
}

// Main button (optional, can be used instead of custom confirm button)
tg.MainButton.setText('✅ Подтвердить выбор');
tg.MainButton.onClick(confirmSelection);

// Initialize
loadGroups();
