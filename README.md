# 🧀 奶酪大盗 - 在线多人推理游戏

一个基于 WebSocket 的实时多人推理游戏，支持在线游玩。

## 🎮 游戏规则

- 玩家们扮演"睡神"，其中一人是"大盗"
- 大盗会在特定时间偷走奶酪
- 玩家需要通过推理找出大盗
- 支持 4-8 人游戏
- 游戏包含多个阶段：角色分配、大盗行动、查验、投票等

## 🚀 部署到 Vercel

### 前置要求

- GitHub 账号
- Vercel 账号（可免费注册）

### 部署步骤

#### 方法一：通过 GitHub 部署（推荐）

1. **创建 GitHub 仓库**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/你的用户名/仓库名.git
   git push -u origin main
   ```

2. **在 Vercel 部署**
   - 访问 [Vercel](https://vercel.com)
   - 点击 "New Project"
   - 导入你的 GitHub 仓库
   - Vercel 会自动检测 Python 项目并配置
   - 点击 "Deploy" 开始部署

3. **等待部署完成**
   - 部署通常需要 1-2 分钟
   - 部署完成后会获得一个 URL（如：`https://your-project.vercel.app`）

#### 方法二：使用 Vercel CLI

```bash
# 安装 Vercel CLI（需要 Node.js）
npm i -g vercel

# 登录
vercel login

# 在项目目录中部署
vercel

# 生产环境部署
vercel --prod
```

### 环境变量配置

如果需要，可以在 Vercel 项目设置中添加环境变量：
- `PYTHON_VERSION`: Python 版本（默认 3.9）

## 📦 本地运行

### 安装依赖

```bash
# 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 运行服务器

```bash
python app.py
```

服务器会在 `http://localhost:5000` 启动，在浏览器中打开即可。

### 测试多人游戏

1. 打开多个浏览器窗口或标签页
2. 每个窗口输入不同的名字
3. 当有 4 个或更多玩家连接时，游戏会自动开始

## 🛠️ 技术栈

- **前端**: HTML5, CSS3, JavaScript (ES6+)
- **后端**: Python 3.9+
- **框架**: Flask
- **实时通信**: Flask-SocketIO (使用轮询传输以适配 Vercel)
- **部署平台**: Vercel

## 📁 项目结构

```
.
├── app.py              # Flask 应用主文件
├── index.html          # 前端页面
├── style.css           # 样式文件
├── app.js              # 前端逻辑
├── requirements.txt    # Python 依赖
├── vercel.json         # Vercel 配置
├── .gitignore          # Git 忽略文件
└── README.md           # 项目说明
```

## 📝 注意事项

### Vercel 限制

- Vercel 的 serverless 环境对 WebSocket 支持有限
- 本项目已配置为优先使用 HTTP 轮询（polling）传输
- 函数执行时间限制为 300 秒（5 分钟）

### 游戏状态

- 游戏状态存储在内存中，服务器重启会丢失
- 每个房间独立运行，互不影响
- 建议使用 Redis 等持久化存储用于生产环境

### 性能优化

- 游戏支持多房间同时运行
- 使用线程处理游戏逻辑，避免阻塞
- 前端使用 Socket.IO 客户端，自动处理重连

## 🐛 故障排除

### 连接失败

- 检查网络连接
- 确认服务器已启动（本地）或已部署（Vercel）
- 查看浏览器控制台的错误信息

### 游戏无法开始

- 确保至少有 4 个玩家连接
- 检查是否有玩家断开连接
- 刷新页面重新连接

### Vercel 部署问题

- 检查 `vercel.json` 配置是否正确
- 确认 `requirements.txt` 中的依赖版本兼容
- 查看 Vercel 部署日志中的错误信息

## 📄 许可证

MIT License

## 🙏 致谢

感谢所有测试和反馈的玩家！

"# danzidadao" 
