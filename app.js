// 游戏客户端逻辑
let socket = null;
let playerId = null;
let playerName = null;
let currentScreen = 'connect';

// DOM 元素
const connectScreen = document.getElementById('connect-screen');
const waitingScreen = document.getElementById('waiting-screen');
const gameScreen = document.getElementById('game-screen');
const connectBtn = document.getElementById('connect-btn');
const playerNameInput = document.getElementById('player-name');
const roomIdInput = document.getElementById('room-id');
const connectStatus = document.getElementById('connect-status');
const waitingStatus = document.getElementById('waiting-status');
const playerList = document.getElementById('player-list');
const gameInfo = document.getElementById('game-info');
const actionArea = document.getElementById('action-area');
const gameLog = document.getElementById('game-log');
const playerIdDisplay = document.getElementById('player-id');
const roleBadge = document.getElementById('role-badge');
const startGameBtn = document.getElementById('start-game-btn');
const startHint = document.getElementById('start-hint');

// 切换屏幕
function showScreen(screenName) {
    connectScreen.classList.remove('active');
    waitingScreen.classList.remove('active');
    gameScreen.classList.remove('active');
    
    if (screenName === 'connect') connectScreen.classList.add('active');
    else if (screenName === 'waiting') waitingScreen.classList.add('active');
    else if (screenName === 'game') gameScreen.classList.add('active');
    
    currentScreen = screenName;
}

// 添加日志
function addLog(message, type = 'normal') {
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    entry.textContent = message;
    gameLog.appendChild(entry);
    gameLog.scrollTop = gameLog.scrollHeight;
}

// 显示状态消息
function showStatus(element, message, type = 'info') {
    element.textContent = message;
    element.className = `status ${type}`;
}

// 连接服务器
connectBtn.addEventListener('click', () => {
    const name = playerNameInput.value.trim();
    const roomId = roomIdInput.value.trim();
    
    if (!name) {
        showStatus(connectStatus, '请输入你的名字', 'error');
        return;
    }
    
    playerName = name;
    connectBtn.disabled = true;
    showStatus(connectStatus, '正在连接...', 'info');
    
    // 连接到服务器（优先使用轮询以适配 Vercel）
    const serverUrl = window.location.origin;
    socket = io(serverUrl, {
        transports: ['polling', 'websocket'],
        upgrade: true,
        rememberUpgrade: false
    });
    
    socket.on('connect', () => {
        showStatus(connectStatus, '连接成功！', 'success');
        socket.emit('join', { name, roomId: roomId || null });
    });
    
    socket.on('connect_error', (error) => {
        showStatus(connectStatus, '连接失败: ' + error.message, 'error');
        connectBtn.disabled = false;
    });
    
    // 监听服务器消息
    setupSocketListeners();
});

// 设置 Socket 监听器
function setupSocketListeners() {
    socket.on('joined', (data) => {
        playerId = data.playerId;
        playerIdDisplay.textContent = playerId;
        showStatus(connectStatus, `已加入房间，你是玩家 ${playerId}`, 'success');
        showScreen('waiting');
        updatePlayerList(data.players || []);
        updateStartButton(data.players && data.players.length >= 2, data.players ? data.players.length : 0);
    });
    
    socket.on('player_joined', (data) => {
        updatePlayerList(data.players || []);
        showStatus(waitingStatus, `玩家 ${data.name} 已加入`, 'info');
        updateStartButton();
    });
    
    socket.on('room_updated', (data) => {
        updateStartButton(data.canStart, data.playerCount);
    });
    
    socket.on('game_start', (data) => {
        showScreen('game');
        roleBadge.textContent = data.role || '等待中...';
        roleBadge.className = `role-badge ${data.role || ''}`;
        displayGameInfo(data);
    });
    
    socket.on('game_message', (data) => {
        if (data.message) {
            addLog(data.message, data.type || 'normal');
        }
        
        if (data.info) {
            displayGameInfo(data.info);
        }
        
        if (data.action) {
            showAction(data.action);
        }
    });
    
    socket.on('game_end', (data) => {
        addLog('=== 游戏结束 ===', 'system');
        if (data.result) {
            addLog(data.result, 'system');
        }
    });
    
    socket.on('error', (data) => {
        addLog('错误: ' + data.message, 'error');
        showStatus(connectStatus, data.message, 'error');
    });
    
    socket.on('disconnect', () => {
        addLog('与服务器断开连接', 'error');
        showStatus(connectStatus, '连接已断开', 'error');
        connectBtn.disabled = false;
    });
}

// 更新玩家列表
function updatePlayerList(players) {
    playerList.innerHTML = '';
    players.forEach((player, index) => {
        const item = document.createElement('div');
        item.className = 'player-item';
        item.textContent = `玩家 ${index + 1}: ${player.name || '未知'}`;
        playerList.appendChild(item);
    });
}

// 更新开始游戏按钮状态
function updateStartButton(canStart = false, playerCount = 0) {
    if (canStart && playerCount >= 2) {
        startGameBtn.style.display = 'block';
        startGameBtn.disabled = false;
        startHint.textContent = `当前有 ${playerCount} 名玩家，可以开始游戏`;
        startHint.style.color = '#4caf50';
    } else {
        startGameBtn.style.display = 'none';
        if (playerCount > 0) {
            startHint.textContent = `当前有 ${playerCount} 名玩家，至少需要2名玩家才能开始`;
            startHint.style.color = '#666';
        } else {
            startHint.textContent = '至少需要2名玩家才能开始';
            startHint.style.color = '#666';
        }
    }
}

// 开始游戏按钮点击事件
startGameBtn.addEventListener('click', () => {
    if (socket && socket.connected) {
        startGameBtn.disabled = true;
        startGameBtn.textContent = '正在开始...';
        socket.emit('start_game');
    }
});

// 显示游戏信息
function displayGameInfo(info) {
    if (!info) return;
    
    let html = '';
    if (info.role) {
        html += `<p><strong>身份:</strong> ${info.role}</p>`;
    }
    if (info.dice) {
        html += `<p><strong>点数:</strong> ${info.dice}点</p>`;
    }
    if (info.status) {
        html += `<p><strong>醒来时奶酪状态:</strong> ${info.status}</p>`;
    }
    if (info.mates) {
        html += `<p><strong>同醒玩家:</strong> ${info.mates}</p>`;
    }
    
    gameInfo.innerHTML = html;
}

// 显示行动选项
function showAction(action) {
    actionArea.innerHTML = '';
    
    if (action.type === 'input') {
        const prompt = document.createElement('p');
        prompt.textContent = action.prompt || '请输入:';
        prompt.style.marginBottom = '15px';
        actionArea.appendChild(prompt);
        
        const input = document.createElement('input');
        input.type = 'text';
        input.placeholder = action.placeholder || '';
        input.className = 'input-group';
        actionArea.appendChild(input);
        
        const btn = document.createElement('button');
        btn.className = 'btn btn-action';
        btn.textContent = '提交';
        btn.onclick = () => {
            const value = input.value.trim();
            if (value) {
                socket.emit('action', { value });
                actionArea.innerHTML = '<p class="waiting-text">已提交，等待中...</p>';
            }
        };
        actionArea.appendChild(btn);
        
        // 回车提交
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                btn.click();
            }
        });
        input.focus();
    } else {
        actionArea.innerHTML = '<p class="waiting-text">' + (action.message || '等待中...') + '</p>';
    }
}

