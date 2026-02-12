import socket
import threading
import random
import time

# 游戏配置
HOST = '0.0.0.0'
PORT = 65432

def send_msg(conn, msg):
    try:
        conn.sendall(msg.encode('utf-8'))
    except:
        pass

def recv_msg(conn):
    try:
        return conn.recv(1024).strip().decode('utf-8')
    except:
        return ""

def game_logic(n, player_sockets):
    print(f"所有 {n} 名玩家已连接，游戏开始！")

    # === 0. 规则配置 ===
    num_accomplices = 0
    if 5 <= n <= 6: num_accomplices = 1
    elif n >= 7: num_accomplices = 2
    is_mutual_recognition = (n == 6 or n == 8)

    # === 1. 初始化分配 ===
    players = list(range(1, n + 1))
    roles = ['睡神'] * n
    thief_idx = random.randint(0, n - 1)
    roles[thief_idx] = '大盗'
    thief_id = thief_idx + 1
    dice = [random.randint(1, 6) for _ in range(n)]
    
    # 预计算时间表，用于后续判断谁能查验
    time_schedule = {t: [] for t in range(1, 7)}
    for idx, d in enumerate(dice):
        time_schedule[d].append(idx + 1)

    # === 2. 发送基础信息 (Phase 1) ===
    # 计算每个人醒来时的状态
    sim_cheese_holder = 0 
    player_init_info = {}

    for t in range(1, 7):
        current_wakers = time_schedule[t]
        if not current_wakers: continue
        
        thief_waking = (thief_id in current_wakers)
        if thief_waking: sim_cheese_holder = thief_id
        
        for pid in current_wakers:
            wake_mates = [p for p in current_wakers if p != pid]
            wake_mates_str = str(wake_mates) if wake_mates else "无"
            
            status_msg = ""
            if pid == thief_id:
                status_msg = "在 (你是大盗)"
            else:
                if thief_waking:
                    status_msg = f"被玩家{thief_id}偷走"
                else:
                    status_msg = "在" if (sim_cheese_holder == 0 or sim_cheese_holder == pid) else "不在"
            
            player_init_info[pid] = {
                "status": status_msg,
                "mates": wake_mates_str,
                "can_check": (not thief_waking) and (len(current_wakers) == 1) # 只有单人醒来且不是大盗才能查
            }

    # 发送基础面板
    for i in range(n):
        pid = i + 1
        info = player_init_info.get(pid, {"status": "未知", "mates": "无", "can_check": False})
        msg = (f"\n=== 你的信息 (玩家{pid}) ===\n"
               f"身份: {roles[i]}\n"
               f"点数: {dice[i]}点\n"
               f"醒来时奶酪状态: {info['status']}\n"
               f"同醒玩家: {info['mates']}\n"
               f"------------------------\n")
        send_msg(player_sockets[i], msg)

    # === 3. 大盗行动阶段 (Phase 2) ===
    accomplice_ids = []
    
    if num_accomplices > 0:
        print("进入大盗指定帮凶阶段...")
        
        # 通知其他人等待
        for i in range(n):
            if i != thief_idx:
                send_msg(player_sockets[i], "等待大盗行动中...\n")
        # 询问大盗
        thief_conn = player_sockets[thief_idx]
        prompt = f"【行动】请输入 {num_accomplices} 个玩家号码作为帮凶 (空格分隔):"
        send_msg(thief_conn, prompt)
        
        resp = recv_msg(thief_conn)
        try:
            parts = resp.split()
            acc_list = [int(x) for x in parts[:num_accomplices] if int(x) != thief_id]
            accomplice_ids = acc_list
        except:
            print("大盗输入无效，无帮凶。")
            send_msg(thief_conn, "输入格式错误，本次无帮凶。\n")
        else:
            time.sleep(5)
            send_msg(thief_conn, "帮凶确认。\n")
        
        # 更新帮凶身份并发送秘密信息
        for acc_id in accomplice_ids:
            if 1 <= acc_id <= n:
                roles[acc_id-1] = "帮凶"
                
        # 分发帮凶通知
        for i in range(n):
            pid = i + 1
            if pid in accomplice_ids:
                partners = [str(x) for x in accomplice_ids if x != pid]
                p_str = ",".join(partners) if partners else "无"
                
                secret = f"\n[系统通知] 你已被选中为 <帮凶>！\n你的同伙: {p_str}\n"
                if is_mutual_recognition:
                    secret += f"大盗是: 玩家{thief_id}\n"
                else:
                    secret += "你 <不知道> 大盗是谁。\n"
                send_msg(player_sockets[i], secret)
                
            elif pid == thief_id and accomplice_ids:
                 send_msg(player_sockets[i], f"\n[系统通知] 你的帮凶是: {accomplice_ids}\n")
    else:
        # 人数不够，无需大盗操作
        pass

    # === 4. 查验行动阶段 (Phase 3) ===
    print("进入玩家查验阶段...")
    targets = [0] * n # 默认都查桌面(0)，实际上没查的人不用这个值
    
    # 定义线程函数
    def handle_checker(idx, conn, can_check):
        if can_check:
            send_msg(conn, "【行动】请输入你想查验的对象号码 (0代表桌面):")
            resp = recv_msg(conn)
            try:
                targets[idx] = int(resp)
                send_msg(conn, "查验请求已提交，等待结算...\n")
            except:
                targets[idx] = 0
                send_msg(conn, "输入错误，默认查桌面。\n")
        else:
            send_msg(conn, "本轮你无法查验 (大盗身份 或 多人同时醒来)，等待其他玩家...\n")

    threads = []
    for i in range(n):
        pid = i + 1
        info = player_init_info.get(pid, {})
        can_check = info.get('can_check', False)
        
        t = threading.Thread(target=handle_checker, args=(i, player_sockets[i], can_check))
        t.start()
        threads.append(t)
        
    for t in threads:
        t.join()

    # === 5. 结算与结果发送 (Phase 4) ===
    time.sleep(10)
    print("计算结果并发送...")
    current_cheese_holder = 0
    results_str_map = [""] * n
    
    for t in range(1, 7):
        current_wakers = time_schedule[t]
        if not current_wakers: continue
        
        simultaneous = len(current_wakers) > 1
        thief_waking = (thief_id in current_wakers)
        
        for pid in current_wakers:
            idx = pid - 1
            target = targets[idx]
            
            # 只有可以查验的人才有结果文本，其他人不显示"错误"
            if not simultaneous and not (pid == thief_id):
                has_cheese = "有" if target == current_cheese_holder else "无"
                t_name = "桌面" if target == 0 else f"玩家{target}"
                results_str_map[idx] += f"[时间{t}] 查验 {t_name} -> 结果: {has_cheese}\n"
        
        # 物理更新
        if thief_waking:
            current_cheese_holder = thief_id

    # 发送查验结果 (不关闭连接)
    for i in range(n):
        conn = player_sockets[i]
        res = results_str_map[i]
        if not res:
            res = "(本局你没有进行有效查验)\n"
        conn.sendall(f"\n=== 天亮了 (查验报告) ===\n{res}\n----------------\n".encode('utf-8'))

    # === 6. 投票阶段 (Phase 5) ===
    print("进入投票阶段...")
    votes = [0] * n

    def handle_vote(idx, conn):
        # 发送带【投票】标签的消息，触发 Client 输入
        send_msg(conn, "【投票】请讨论并投票，输入你认为是大盗的玩家号码:")
        resp = recv_msg(conn)
        try:
            v_target = int(resp)
            votes[idx] = v_target
            send_msg(conn, f"已投给: {v_target}号\n")
        except:
            votes[idx] = 0
            send_msg(conn, "无效票 (视为弃权)\n")

    vote_threads = []
    for i in range(n):
        t = threading.Thread(target=handle_vote, args=(i, player_sockets[i]))
        t.start()
        vote_threads.append(t)
    for t in vote_threads: t.join()

    # 统计投票
    vote_count = {}
    for v in votes:
        if v > 0:
            vote_count[v] = vote_count.get(v, 0) + 1
    
    # 构建投票结果字符串 "玩家1: 2票, 玩家3: 1票"
    vote_result_str = ", ".join([f"玩家{k}({v}票)" for k,v in vote_count.items()])
    if not vote_result_str: vote_result_str = "无有效投票"

    # === 7. 最终结算发送 ===
    final_loc = "桌面" if current_cheese_holder == 0 else f"玩家{current_cheese_holder}"
    
    for i in range(n):
        conn = player_sockets[i]
        
        full_msg = (f"\n=== 最终结局 ===\n"
                    f"大家投票结果: {vote_result_str}\n"
                    f"----------------\n"
                    f"真实奶酪位置: {final_loc}\n"
                    f"大盗是: 玩家{thief_id}\n"
                    f"帮凶是: {accomplice_ids}\n"
                    f"游戏结束！")
        send_msg(conn, full_msg)
        conn.close()
    
    print("游戏正常结束，连接已关闭。")

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # 允许端口复用，避免重启报错
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    print(f"服务器运行在 {HOST}:{PORT}")
    
    try:
        n = int(input("请输入通过网络游玩的人数: "))
    except:
        n = 4
    
    players = []
    print(f"等待 {n} 人连接...")
    while len(players) < n:
        conn, addr = server.accept()
        print(f"P{len(players)+1} 连接: {addr}")
        send_msg(conn, f"欢迎 P{len(players)+1}. 等待其他人...\n")
        players.append(conn)
        
    game_logic(n, players)
    server.close()

if __name__ == "__main__":
    start_server()