#!/usr/bin/env python3
"""Gitee → 飞书 Webhook 转接服务

接收 Gitee 推送事件，转换为飞书机器人消息格式后推送。
"""

import json
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime

# ===== 配置 =====
FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/cf182eb9-1cff-4960-acde-a80c3d92807d"
PORT = 9099

class GiteeWebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b'Invalid JSON')
            return
        
        # 解析 Gitee 推送事件
        event = self.headers.get('X-Gitee-Event', '')
        message = self.parse_event(event, data)
        
        if message:
            self.send_to_feishu(message)
        
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'OK')

    def parse_event(self, event, data):
        """将 Gitee 事件转换为飞书消息"""
        repo = data.get('repository', {}).get('full_name', 'unknown')
        
        if event == 'Push Hook' or 'push' in event:
            user = data.get('user_name', 'unknown')
            branch = data.get('ref', '').replace('refs/heads/', '')
            commits = data.get('commits', [])
            commit_count = len(commits)
            
            lines = [f"📦 **{repo}** 代码推送通知\n"]
            lines.append(f"👤 推送人: {user}")
            lines.append(f"🌿 分支: {branch}")
            lines.append(f"📝 提交数: {commit_count}")
            
            for c in commits[:3]:  # 最多显示3条
                msg = c.get('message', '').split('\n')[0][:60]
                lines.append(f"  - {msg}")
            
            if commit_count > 3:
                lines.append(f"  ... 还有 {commit_count - 3} 条提交")
            
            lines.append(f"\n🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            return '\n'.join(lines)
        
        elif event == 'Pull Request Hook' or 'pull_request' in event:
            action = data.get('action', '')
            pr = data.get('pull_request', {})
            title = pr.get('title', '')
            user = pr.get('user', {}).get('login', '')
            return f"🔀 **PR 通知** [{action}]\n仓库: {repo}\n标题: {title}\n提交人: {user}"
        
        elif event == 'Issues Hook' or 'issues' in event:
            action = data.get('action', '')
            issue = data.get('issue', {})
            title = issue.get('title', '')
            user = issue.get('user', {}).get('login', '')
            return f"📋 **Issue 通知** [{action}]\n仓库: {repo}\n标题: {title}\n提交人: {user}"
        
        return None

    def send_to_feishu(self, message):
        """发送到飞书"""
        payload = json.dumps({
            "msg_type": "text",
            "content": {"text": message}
        }).encode('utf-8')
        
        req = urllib.request.Request(
            FEISHU_WEBHOOK,
            data=payload,
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                result = resp.read().decode()
                print(f"飞书响应: {result}")
        except Exception as e:
            print(f"发送失败: {e}")

    def log_message(self, format, *args):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {args[0]}")

if __name__ == '__main__':
    print(f"🚀 Gitee → 飞书转接服务启动，端口: {PORT}")
    print(f"📡 Gitee Webhook URL: http://<你的IP>:{PORT}")
    print(f"🔗 飞书 Webhook: {FEISHU_WEBHOOK[:50]}...")
    server = HTTPServer(('0.0.0.0', PORT), GiteeWebhookHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止")
