from flask import Flask, send_from_directory, request
from flask_socketio import SocketIO, emit, join_room, leave_room
import random
import threading
import time
from collections import defaultdict

app = Flask(__name__, static_folder='.')
app.config['SECRET_KEY'] = 'cheese-thief-game-secret-key'
# 使用 polling 传输方式以适配 Vercel
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading', 
                    transports=['polling', 'websocket'], ping_timeout=60, ping_interval=25)

# 游戏状态管理
rooms = defaultdict(dict)  # room_id -> {players: [], game_state: {}}
player_rooms = {}  # socket_id -> room_id

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

@socketio.on('connect')
def handle_connect():
    print(f'客户端连接: {request.sid}')

@socketio.on('disconnect')
def handle_disconnect():
    print(f'客户端断开: {request.sid}')
    room_id = player_rooms.get(request.sid)
    if room_id and room_id in rooms:
        room = rooms[room_id]
        if request.sid in room['players']:
            room['players'] = [p for p in room['players'] if p['sid'] != request.sid]
            leave_room(room_id)
            socketio.emit('player_left', {'players': [{'name': p['name']} for p in room['players']]}, room=room_id)

@socketio.on('join')
def handle_join(data):
    name = data.get('name', '玩家')
    room_id = data.get('roomId') or 'default'
    
    if room_id not in rooms:
        rooms[room_id] = {'players': [], 'game_state': None, 'game_active': False}
    
    room = rooms[room_id]
    
    if room['game_active']:
        emit('error', {'message': '游戏已开始，无法加入'})
        return
    
    player_id = len(room['players']) + 1
    player = {
        'sid': request.sid,
        'name': name,
        'id': player_id
    }
    
    room['players'].append(player)
    player_rooms[request.sid] = room_id
    join_room(room_id)
    
    emit('joined', {
        'playerId': player_id,
        'players': [{'name': p['name']} for p in room['players']]
    })
    
    socketio.emit('player_joined', {
        'name': name,
        'players': [{'name': p['name']} for p in room['players']]
    }, room=room_id)
    
    # 通知所有玩家更新状态（可以手动开始）
    socketio.emit('room_updated', {
        'playerCount': len(room['players']),
        'canStart': len(room['players']) >= 2 and not room['game_active']
    }, room=room_id)

@socketio.on('start_game')
def handle_start_game():
    room_id = player_rooms.get(request.sid)
    if not room_id or room_id not in rooms:
        emit('error', {'message': '未找到房间'})
        return
    
    room = rooms[room_id]
    
    if room['game_active']:
        emit('error', {'message': '游戏已开始'})
        return
    
    if len(room['players']) < 2:
        emit('error', {'message': '至少需要2名玩家才能开始游戏'})
        return
    
    # 开始游戏
    start_game(room_id)

@socketio.on('action')
def handle_action(data):
    room_id = player_rooms.get(request.sid)
    if not room_id or room_id not in rooms:
        return
    
    room = rooms[room_id]
    game_state = room.get('game_state')
    
    if not game_state:
        return
    
    value = data.get('value', '').strip()
    player_sid = request.sid
    
    # 处理玩家行动
    if 'waiting_actions' in game_state:
        if player_sid in game_state['waiting_actions']:
            game_state['waiting_actions'][player_sid] = value
            game_state['action_received'].set()

def start_game(room_id):
    room = rooms[room_id]
    if room['game_active']:
        return
    
    room['game_active'] = True
    n = len(room['players'])
    
    # 初始化游戏状态
    game_state = {
        'players': room['players'],
        'n': n,
        'roles': ['睡神'] * n,
        'dice': [random.randint(1, 6) for _ in range(n)],
        'thief_id': None,
        'accomplices': [],
        'phase': 'init',
        'waiting_actions': {},
        'action_received': threading.Event()
    }
    
    # 分配角色
    thief_idx = random.randint(0, n - 1)
    game_state['roles'][thief_idx] = '大盗'
    game_state['thief_id'] = thief_idx + 1
    
    # 计算帮凶数量
    num_accomplices = 0
    if 5 <= n <= 6:
        num_accomplices = 1
    elif n >= 7:
        num_accomplices = 2
    
    game_state['num_accomplices'] = num_accomplices
    game_state['is_mutual_recognition'] = (n == 6 or n == 8)
    
    room['game_state'] = game_state
    
    # 发送游戏开始消息
    socketio.emit('game_start', {
        'role': '等待分配'
    }, room=room_id)
    
    # 开始游戏逻辑
    threading.Thread(target=run_game, args=(room_id,), daemon=True).start()

def run_game(room_id):
    room = rooms[room_id]
    game_state = room['game_state']
    n = game_state['n']
    
    # Phase 1: 发送基础信息
    time_schedule = {t: [] for t in range(1, 7)}
    for idx, d in enumerate(game_state['dice']):
        time_schedule[d].append(idx + 1)
    
    sim_cheese_holder = 0
    player_init_info = {}
    
    for t in range(1, 7):
        current_wakers = time_schedule[t]
        if not current_wakers:
            continue
        
        thief_waking = (game_state['thief_id'] in current_wakers)
        if thief_waking:
            sim_cheese_holder = game_state['thief_id']
        
        for pid in current_wakers:
            wake_mates = [p for p in current_wakers if p != pid]
            wake_mates_str = str(wake_mates) if wake_mates else "无"
            
            if pid == game_state['thief_id']:
                status_msg = "在 (你是大盗)"
            else:
                if thief_waking:
                    status_msg = f"被玩家{game_state['thief_id']}偷走"
                else:
                    status_msg = "在" if (sim_cheese_holder == 0 or sim_cheese_holder == pid) else "不在"
            
            player_init_info[pid] = {
                "status": status_msg,
                "mates": wake_mates_str,
                "can_check": (not thief_waking) and (len(current_wakers) == 1)
            }
    
    # 发送初始信息
    for i, player in enumerate(game_state['players']):
        pid = i + 1
        info = player_init_info.get(pid, {"status": "未知", "mates": "无", "can_check": False})
        
        socketio.emit('game_message', {
            'message': f'\n=== 你的信息 (玩家{pid}) ===\n身份: {game_state["roles"][i]}\n点数: {game_state["dice"][i]}点\n醒来时奶酪状态: {info["status"]}\n同醒玩家: {info["mates"]}\n',
            'info': {
                'role': game_state['roles'][i],
                'dice': game_state['dice'][i],
                'status': info['status'],
                'mates': info['mates']
            }
        }, room=player['sid'])
    
    time.sleep(2)
    
    # Phase 2: 大盗行动
    if game_state['num_accomplices'] > 0:
        thief_player = game_state['players'][game_state['thief_id'] - 1]
        
        for player in game_state['players']:
            if player['id'] != game_state['thief_id']:
                socketio.emit('game_message', {
                    'message': '等待大盗行动中...\n',
                    'action': {'type': 'message', 'message': '等待大盗行动中...'}
                }, room=player['sid'])
        
        socketio.emit('game_message', {
            'message': f'【行动】请输入 {game_state["num_accomplices"]} 个玩家号码作为帮凶 (空格分隔):',
            'action': {
                'type': 'input',
                'prompt': f'【行动】请输入 {game_state["num_accomplices"]} 个玩家号码作为帮凶 (空格分隔):',
                'placeholder': '例如: 2 3'
            }
        }, room=thief_player['sid'])
        
        # 等待大盗输入
        game_state['waiting_actions'] = {thief_player['sid']: None}
        game_state['action_received'].clear()
        
        if game_state['action_received'].wait(timeout=60):
            resp = game_state['waiting_actions'].get(thief_player['sid'], '')
            try:
                parts = resp.split()
                acc_list = [int(x) for x in parts[:game_state['num_accomplices']] if int(x) != game_state['thief_id'] and 1 <= int(x) <= n]
                game_state['accomplices'] = acc_list[:game_state['num_accomplices']]
                
                # 更新角色
                for acc_id in game_state['accomplices']:
                    if 1 <= acc_id <= n:
                        game_state['roles'][acc_id - 1] = "帮凶"
                
                # 发送帮凶通知
                for player in game_state['players']:
                    pid = player['id']
                    if pid in game_state['accomplices']:
                        partners = [str(x) for x in game_state['accomplices'] if x != pid]
                        p_str = ",".join(partners) if partners else "无"
                        secret = f'\n[系统通知] 你已被选中为 <帮凶>！\n你的同伙: {p_str}\n'
                        if game_state['is_mutual_recognition']:
                            secret += f'大盗是: 玩家{game_state["thief_id"]}\n'
                        else:
                            secret += '你 <不知道> 大盗是谁。\n'
                        socketio.emit('game_message', {
                            'message': secret,
                            'info': {'role': '帮凶'}
                        }, room=player['sid'])
                    elif pid == game_state['thief_id']:
                        socketio.emit('game_message', {
                            'message': f'\n[系统通知] 你的帮凶是: {game_state["accomplices"]}\n'
                        }, room=player['sid'])
            except:
                pass
    
    time.sleep(2)
    
    # Phase 3: 查验阶段
    targets = [0] * n
    game_state['waiting_actions'] = {}
    
    for i, player in enumerate(game_state['players']):
        pid = i + 1
        info = player_init_info.get(pid, {})
        can_check = info.get('can_check', False)
        
        if can_check:
            socketio.emit('game_message', {
                'message': '【行动】请输入你想查验的对象号码 (0代表桌面):',
                'action': {
                    'type': 'input',
                    'prompt': '【行动】请输入你想查验的对象号码 (0代表桌面):',
                    'placeholder': '0 或玩家号码'
                }
            }, room=player['sid'])
            game_state['waiting_actions'][player['sid']] = None
        else:
            socketio.emit('game_message', {
                'message': '本轮你无法查验 (大盗身份 或 多人同时醒来)，等待其他玩家...\n',
                'action': {'type': 'message', 'message': '等待其他玩家...'}
            }, room=player['sid'])
    
    # 等待所有查验
    if game_state['waiting_actions']:
        for sid in game_state['waiting_actions'].keys():
            game_state['action_received'].clear()
            if game_state['action_received'].wait(timeout=60):
                try:
                    resp = game_state['waiting_actions'].get(sid, '0')
                    player_idx = next(i for i, p in enumerate(game_state['players']) if p['sid'] == sid)
                    targets[player_idx] = int(resp) if resp.isdigit() else 0
                except:
                    pass
    
    time.sleep(2)
    
    # Phase 4: 结算查验结果
    current_cheese_holder = 0
    results_str_map = [""] * n
    
    for t in range(1, 7):
        current_wakers = time_schedule[t]
        if not current_wakers:
            continue
        
        simultaneous = len(current_wakers) > 1
        thief_waking = (game_state['thief_id'] in current_wakers)
        
        for pid in current_wakers:
            idx = pid - 1
            target = targets[idx]
            
            if not simultaneous and pid != game_state['thief_id']:
                has_cheese = "有" if target == current_cheese_holder else "无"
                t_name = "桌面" if target == 0 else f"玩家{target}"
                results_str_map[idx] += f"[时间{t}] 查验 {t_name} -> 结果: {has_cheese}\n"
        
        if thief_waking:
            current_cheese_holder = game_state['thief_id']
    
    # 发送查验结果
    for i, player in enumerate(game_state['players']):
        res = results_str_map[i]
        if not res:
            res = "(本局你没有进行有效查验)\n"
        socketio.emit('game_message', {
            'message': f'\n=== 天亮了 (查验报告) ===\n{res}\n----------------\n'
        }, room=player['sid'])
    
    time.sleep(3)
    
    # Phase 5: 投票阶段
    votes = [0] * n
    game_state['waiting_actions'] = {}
    
    for i, player in enumerate(game_state['players']):
        socketio.emit('game_message', {
            'message': '【投票】请讨论并投票，输入你认为是大盗的玩家号码:',
            'action': {
                'type': 'input',
                'prompt': '【投票】请讨论并投票，输入你认为是大盗的玩家号码:',
                'placeholder': '玩家号码'
            }
        }, room=player['sid'])
        game_state['waiting_actions'][player['sid']] = None
    
    # 等待所有投票
    for sid in game_state['waiting_actions'].keys():
        game_state['action_received'].clear()
        if game_state['action_received'].wait(timeout=120):
            try:
                resp = game_state['waiting_actions'].get(sid, '0')
                player_idx = next(i for i, p in enumerate(game_state['players']) if p['sid'] == sid)
                votes[player_idx] = int(resp) if resp.isdigit() else 0
            except:
                pass
    
    # 统计投票
    vote_count = {}
    for v in votes:
        if v > 0:
            vote_count[v] = vote_count.get(v, 0) + 1
    
    vote_result_str = ", ".join([f"玩家{k}({v}票)" for k, v in vote_count.items()])
    if not vote_result_str:
        vote_result_str = "无有效投票"
    
    # Phase 6: 最终结果
    final_loc = "桌面" if current_cheese_holder == 0 else f"玩家{current_cheese_holder}"
    
    result_msg = (f'\n=== 最终结局 ===\n'
                 f'大家投票结果: {vote_result_str}\n'
                 f'----------------\n'
                 f'真实奶酪位置: {final_loc}\n'
                 f'大盗是: 玩家{game_state["thief_id"]}\n'
                 f'帮凶是: {game_state["accomplices"]}\n'
                 f'游戏结束！')
    
    socketio.emit('game_end', {
        'result': result_msg
    }, room=room_id)
    
    # 重置房间
    time.sleep(5)
    room['game_active'] = False
    room['game_state'] = None

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)

