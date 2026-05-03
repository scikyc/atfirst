#!/usr/bin/env node
/**
 * Gitee → 飞书 Webhook 转接服务
 */

const http = require('http');
const https = require('https');
const url = require('url');

const FEISHU_WEBHOOK = 'https://open.feishu.cn/open-apis/bot/v2/hook/cf182eb9-1cff-4960-acde-a80c3d92807d';
const PORT = 9099;

function sendToFeishu(message) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({
      msg_type: 'text',
      content: { text: message }
    });

    const options = {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    };

    const req = https.request(FEISHU_WEBHOOK, options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        console.log(`飞书响应: ${data}`);
        resolve(data);
      });
    });
    req.on('error', reject);
    req.write(payload);
    req.end();
  });
}

function parseGiteeEvent(event, data) {
  const repo = data.repository?.full_name || 'unknown';

  if (event === 'Push Hook' || event?.includes('push')) {
    const user = data.user_name || 'unknown';
    const branch = (data.ref || '').replace('refs/heads/', '');
    const commits = data.commits || [];

    let lines = [`📦 **${repo}** 代码推送通知\n`];
    lines.push(`👤 推送人: ${user}`);
    lines.push(`🌿 分支: ${branch}`);
    lines.push(`📝 提交数: ${commits.length}`);

    commits.slice(0, 3).forEach(c => {
      const msg = (c.message || '').split('\n')[0].slice(0, 60);
      lines.push(`  - ${msg}`);
    });

    if (commits.length > 3) lines.push(`  ... 还有 ${commits.length - 3} 条提交`);
    lines.push(`\n🕐 ${new Date().toLocaleString('zh-CN')}`);
    return lines.join('\n');
  }

  if (event === 'Pull Request Hook' || event?.includes('pull')) {
    const action = data.action || '';
    const pr = data.pull_request || {};
    const title = pr.title || '';
    const user = pr.user?.login || '';
    return `🔀 **PR 通知** [${action}]\n仓库: ${repo}\n标题: ${title}\n提交人: ${user}`;
  }

  if (event === 'Issues Hook' || event?.includes('issues')) {
    const action = data.action || '';
    const issue = data.issue || {};
    const title = issue.title || '';
    const user = issue.user?.login || '';
    return `📋 **Issue 通知** [${action}]\n仓库: ${repo}\n标题: ${title}\n提交人: ${user}`;
  }

  return null;
}

const server = http.createServer(async (req, res) => {
  if (req.method === 'POST') {
    let body = '';
    req.on('data', chunk => body += chunk);
    req.on('end', async () => {
      try {
        const data = JSON.parse(body);
        const event = req.headers['x-gitee-event'] || '';
        const message = parseGiteeEvent(event, data);

        if (message) {
          await sendToFeishu(message);
        }

        res.writeHead(200);
        res.end('OK');
      } catch (err) {
        console.error('处理错误:', err.message);
        res.writeHead(400);
        res.end('Invalid request');
      }
    });
  } else {
    res.writeHead(200);
    res.end('Gitee → 飞书转接服务运行中');
  }
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`🚀 Gitee → 飞书转接服务启动，端口: ${PORT}`);
  console.log(`📡 外网 URL: https://gitee-notify.loca.lt`);
  console.log(`🔗 飞书 Webhook: ${FEISHU_WEBHOOK.slice(0, 50)}...`);
});
