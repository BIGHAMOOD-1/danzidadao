# 部署指南

## 快速部署到 Vercel

### 1. 准备 GitHub 仓库

```bash
# 初始化 Git（如果还没有）
git init

# 添加所有文件
git add .

# 提交
git commit -m "准备部署到 Vercel"

# 在 GitHub 创建新仓库，然后推送
git remote add origin https://github.com/你的用户名/仓库名.git
git branch -M main
git push -u origin main
```

### 2. 在 Vercel 部署

1. 访问 https://vercel.com
2. 使用 GitHub 账号登录
3. 点击 "Add New Project"
4. 选择你的仓库
5. Vercel 会自动检测配置：
   - Framework Preset: Other
   - Root Directory: `./`
   - Build Command: (留空)
   - Output Directory: (留空)
   - Install Command: `pip install -r requirements.txt`
6. 点击 "Deploy"

### 3. 等待部署完成

- 部署通常需要 1-3 分钟
- 查看部署日志确认没有错误
- 部署成功后访问提供的 URL

### 4. 测试游戏

1. 打开部署的 URL
2. 在多个浏览器窗口/标签页中打开
3. 每个窗口输入不同的名字并连接
4. 当有 4 个或更多玩家时，游戏会自动开始

## 常见问题

### Q: 部署失败怎么办？

A: 检查以下几点：
- 确保 `requirements.txt` 中的依赖版本正确
- 检查 `vercel.json` 配置是否正确
- 查看 Vercel 部署日志中的具体错误信息

### Q: WebSocket 连接失败？

A: Vercel 对 WebSocket 支持有限，本项目已配置为使用 HTTP 轮询。如果仍有问题：
- 检查浏览器控制台错误
- 确认 Socket.IO 客户端版本兼容
- 尝试刷新页面重新连接

### Q: 如何更新代码？

A: 
1. 修改代码后提交到 GitHub
2. Vercel 会自动检测并重新部署
3. 或者手动在 Vercel 控制台触发部署

## 本地测试

在部署前，建议先在本地测试：

```bash
# 安装依赖
pip install -r requirements.txt

# 运行服务器
python app.py

# 在浏览器打开 http://localhost:5000
```

## 环境变量（可选）

如果需要，可以在 Vercel 项目设置中添加：
- `PYTHON_VERSION`: 指定 Python 版本（默认 3.9）




