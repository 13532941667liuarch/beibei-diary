#!/usr/bin/env python3
"""
AI 资讯简报自动发送脚本
每天从 aihot.virxact.com 抓取 AI 资讯并发送到 QQ 邮箱
"""

import os
import json
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import urllib.request
import urllib.error

# ========== 配置 ==========
SMTP_SERVER = "smtp.qq.com"
SMTP_PORT = 465  # SSL 端口
SENDER_EMAIL = os.environ.get("SENDER_EMAIL", "1395301942@qq.com")
SENDER_PASSWORD = os.environ.get("QQ_MAIL_AUTH_CODE")  # GitHub Secret
RECEIVER_EMAIL = os.environ.get("RECEIVER_EMAIL", "1395301942@qq.com")

AIHOT_API_URL = "https://aihot.virxact.com/api/public/items?mode=selected&take=50"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"


def fetch_ai_news():
    """从 aihot API 抓取最近 24 小时的 AI 资讯"""
    since = (datetime.utcnow() - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    url = f"{AIHOT_API_URL}&since={since}"

    headers = {"User-Agent": USER_AGENT}

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data.get("items", [])
    except Exception as e:
        print(f"❌ 抓取资讯失败: {e}")
        return []


def categorize_news(items):
    """将资讯按分类整理"""
    categories = {}
    for item in items:
        category = item.get("category", "未分类")
        if category not in categories:
            categories[category] = []
        categories[category].append(item)
    return categories


def generate_email_content(items):
    """生成邮件正文（纯文本，简洁格式）"""
    today = datetime.now().strftime("%Y-%m-%d")
    categories = categorize_news(items)

    lines = [f"AI HOT 资讯简报 · {today}\n"]
    lines.append("=" * 40 + "\n")

    if not items:
        lines.append("今日暂无 AI 资讯更新\n")
    else:
        # 定义分类顺序
        category_order = ["模型发布/更新", "产品发布/更新", "行业动态", "技术突破", "投融资", "其他"]
        # 按定义顺序输出，未定义的分类放最后
        output_categories = []
        for cat in category_order:
            if cat in categories:
                output_categories.append(cat)
        for cat in categories:
            if cat not in output_categories:
                output_categories.append(cat)

        idx = 1
        for cat in output_categories:
            lines.append(f"\n【{cat}】")
            for item in categories[cat]:
                title = item.get("title", "无标题")
                url = item.get("url", "")
                lines.append(f"{idx}. {title}")
                if url:
                    lines.append(f"   → {url}")
                idx += 1

    lines.append("\n" + "=" * 40)
    lines.append("\n完整简报：https://aihot.virxact.com")
    lines.append(f"\n发送时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} (GitHub Actions 自动发送)")

    return "\n".join(lines)


def send_email(content, item_count):
    """发送邮件"""
    if not SENDER_PASSWORD:
        print("❌ 错误：未设置 QQ_MAIL_AUTH_CODE 环境变量")
        return False

    today = datetime.now().strftime("%Y-%m-%d")
    subject = f"AI HOT 简报 · {today}"

    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECEIVER_EMAIL
    msg["Subject"] = subject

    msg.attach(MIMEText(content, "plain", "utf-8"))

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, context=context) as server:
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())
        print(f"✅ 邮件发送成功！共 {item_count} 条资讯")
        return True
    except Exception as e:
        print(f"❌ 邮件发送失败: {e}")
        return False


def main():
    """主函数"""
    print("🚀 开始执行 AI 资讯简报发送任务...")

    # 1. 抓取资讯
    print("📡 正在抓取 AI 资讯...")
    items = fetch_ai_news()
    print(f"✅ 抓取到 {len(items)} 条资讯")

    # 2. 生成邮件内容
    print("📝 生成邮件内容...")
    content = generate_email_content(items)

    # 3. 发送邮件
    print("📧 发送邮件...")
    success = send_email(content, len(items))

    if success:
        print("🎉 任务完成！")
    else:
        print("⚠️ 任务失败，请检查日志")
        exit(1)


if __name__ == "__main__":
    main()
