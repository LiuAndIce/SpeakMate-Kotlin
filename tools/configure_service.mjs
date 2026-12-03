import { readFileSync, mkdirSync, writeFileSync, existsSync } from 'node:fs';
import { randomBytes } from 'node:crypto';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const source = process.argv[2];
if (!source) throw new Error('请提供含有 DeepSeek API Key 的本地文本文件路径。');
const key = readFileSync(source, 'utf8').match(/sk-[A-Za-z0-9_-]{16,}/)?.[0];
if (!key) throw new Error('未识别到 API Key，未输出文件内容。');
const directory = resolve(root, '.secrets');
mkdirSync(directory, { recursive: true });
const target = resolve(directory, 'service.env');
const previous = existsSync(target) ? readFileSync(target, 'utf8') : '';
const code = previous.match(/^AI_ACCESS_CODE=(.+)$/m)?.[1] || randomBytes(18).toString('base64url');
writeFileSync(target, `DEEPSEEK_API_KEY=${key}\nDEEPSEEK_MODEL=deepseek-flash\nAI_ACCESS_CODE=${code}\nPORT=8765\nBIND_HOST=127.0.0.1\nPUBLIC_ORIGIN=\nLOCAL_AUTO_AUTH=true\nDAILY_REQUEST_LIMIT=300\n`, { mode: 0o600 });
writeFileSync(resolve(directory, '访问说明.txt'), `AI 访问口令：${code}\n\n仅在服务器网站的“个人中心 → AI 服务”使用此口令。\n它不是 DeepSeek API Key。本机预览自动授权，无需输入。\n手机 Android 配置：服务地址为部署后的 HTTPS 域名 + /api/chat/completions，密钥栏填写本访问口令，模型填 deepseek-flash。\n公开部署需在 service.env 设置实际 PUBLIC_ORIGIN，并将 LOCAL_AUTO_AUTH 改为 false。\n`, { mode: 0o600 });
console.log('已将服务凭证写入私有配置；密钥未输出。');
