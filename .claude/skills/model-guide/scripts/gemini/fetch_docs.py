"""【Google Gemini 专用】抓取 ai.google.dev 文档页并转为结构化文本（ROW: 格式）。

用法:
    python scripts/gemini/fetch_docs.py <别名或URL> [-o 输出.txt]
    python scripts/gemini/fetch_docs.py models pricing deprecations -o out/
    python scripts/gemini/fetch_docs.py models --max-age-days 3
    python scripts/gemini/fetch_docs.py models --allow-stale   # 仅排查用

说明:
    - ai.google.dev / cloud.google.com 在本项目网络下直连超时，allorigins/codetabs 等
      公共代理对 Google 源站返回 520/522；**经实测 proxy.cors.sh 通道可用**
    - 已验证可用的页面（/gemini-api/docs/ 别名）：
        models（模型清单）、pricing（价格）、deprecations（关停计划）
    - AI Studio 定价页（aistudio.google.com/docs/pricing）是交叉核对来源，页面为 SPA
      且本脚本 curl 通道通常不可达，请用浏览器 / WebFetch（带 ?v=fresh1）核对。
    - **快照新鲜度**：每次请求自动追加 v=fresh<时间戳> 缓存破坏参数；models/pricing
      会校验页面 Last updated，超过 --max-age-days（默认 7）的旧快照或缺少 Last updated
      标记的广告/错误页都会拒绝并重试其他代理。2026-11-30 曾因代理返回 2026-10-28
      旧页而漏掉 gemini-4-carbon / hydrogen / neon。

示例:
    python scripts/gemini/fetch_docs.py models pricing -o _g_gemini/
    python scripts/gemini/verify_models.py _g_gemini/models.txt _g_gemini/pricing.txt
"""
import re, sys, os, subprocess, html as H, time, datetime

PROXIES = [
    "https://proxy.cors.sh/",
    "https://corsproxy.org/?",
    "https://api.allorigins.win/raw?url=",
]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"

# 这些页面必须校验快照日期（公共代理会缓存数月前旧页）
FRESH_REQUIRED = {"models", "pricing"}
LAST_UPDATED_RE = re.compile(r"Last updated\s+(\d{4}-\d{2}-\d{2})", re.I)


def add_cache_buster(url, attempt):
    """给目标 URL 加唯一 v 参数，绕过代理/CDN 旧缓存。"""
    if re.search(r"[?&]v=", url):
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}v=fresh{int(time.time())}-{attempt}"


def needs_fresh(target, url):
    """别名或完整 URL 命中 models/pricing 时需要新鲜度校验。"""
    if target in FRESH_REQUIRED:
        return True
    return bool(re.search(r"/gemini-api/docs/(?:models|pricing)(?:[?#]|$)", url))


def last_updated(html):
    m = LAST_UPDATED_RE.search(html)
    return m.group(1) if m else None


def snapshot_state(date_str, max_age_days):
    """fresh / stale / unknown"""
    if not date_str:
        return "unknown"
    try:
        d = datetime.date.fromisoformat(date_str)
    except ValueError:
        return "unknown"
    return "fresh" if (datetime.date.today() - d).days <= max_age_days else "stale"


def fetch(url, out_html, max_tries=6, max_age_days=7, require_fresh=False):
    """多代理轮询重试，并校验页面 Last updated 快照日期。

    - 每次尝试自动追加 v=fresh<时间戳> 缓存破坏参数
    - require_fresh=True 时拒绝 stale 快照与无 Last updated 的广告/错误页，并换代理/缓存键重试
    - require_fresh=False 时无日期页仅告警并按体积接受（兼容 deprecations 等页）
    """
    for attempt in range(max_tries):
        proxy = PROXIES[attempt % len(PROXIES)]
        req_url = add_cache_buster(url, attempt)
        subprocess.run(["curl", "-sL", "--max-time", "60", "--tlsv1.2", "-A", UA,
                        proxy + req_url, "-o", out_html, "-w", "%{http_code}"],
                       capture_output=True, text=True)
        if not (os.path.exists(out_html) and os.path.getsize(out_html) > 30000):
            continue
        raw = open(out_html, encoding="utf-8", errors="replace").read()
        date_str = last_updated(raw)
        state = snapshot_state(date_str, max_age_days)
        if state == "stale" and require_fresh:
            print(f"  ! attempt {attempt + 1}/{max_tries}: stale snapshot "
                  f"(Last updated {date_str}), retrying with new cache key", flush=True)
            continue
        if state == "unknown" and require_fresh:
            print(f"  ! attempt {attempt + 1}/{max_tries}: no Last updated marker "
                  f"(likely ad/error page), retrying", flush=True)
            continue
        if state == "unknown":
            print(f"  ! attempt {attempt + 1}: no Last updated marker; accepted by size", flush=True)
        elif state == "stale":
            print(f"  ! warning: stale snapshot (Last updated {date_str}) accepted "
                  f"because require_fresh=False", flush=True)
        else:
            print(f"  · attempt {attempt + 1}: snapshot Last updated {date_str} (fresh)", flush=True)
        return True
    return False


def to_text(src):
    body = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', src, flags=re.S)
    body = re.sub(r'<tr[^>]*>', '\nROW: ', body)
    body = re.sub(r'<t[dh][^>]*>', ' | ', body)
    body = re.sub(r'<h([1-4])[^>]*>', r'\n\nH\1: ', body)
    body = re.sub(r'<li[^>]*>', '\n- ', body)
    body = re.sub(r'<p[^>]*>', '\n', body)
    body = re.sub(r'<[^>]+>', '', body)
    body = H.unescape(body)
    body = re.sub(r'[ \t]+', ' ', body)
    body = re.sub(r'\n\s*\n+', '\n', body)
    return body


def main():
    args = sys.argv[1:]
    targets, out = [], None
    max_age_days, allow_stale = 7, False
    i = 0
    while i < len(args):
        a = args[i]
        if a == '-o':
            out = args[i + 1]; i += 2
        elif a == '--max-age-days':
            max_age_days = int(args[i + 1]); i += 2
        elif a == '--allow-stale':
            allow_stale = True; i += 1
        else:
            targets.append(a); i += 1
    if not targets:
        raise SystemExit('用法: python scripts/gemini/fetch_docs.py <别名或URL> [-o 输出] '
                         '[--max-age-days N] [--allow-stale]')

    for t in targets:
        url = t if t.startswith('http') else f'https://ai.google.dev/gemini-api/docs/{t}'
        name = re.sub(r'[^a-z0-9]+', '_', t.lower()).strip('_') or 'page'
        tmp = f'_gemini_{name}.html'
        require_fresh = needs_fresh(t, url) and not allow_stale
        try:
            if not fetch(url, tmp, max_age_days=max_age_days, require_fresh=require_fresh):
                hint = '（旧快照被拒绝或通道不可达；可加 --allow-stale 排查）' if require_fresh else ''
                print(f'{t}: 抓取失败{hint}', flush=True)
                continue
            raw = open(tmp, encoding='utf-8', errors='replace').read()
            text = to_text(raw)
            if out and len(targets) == 1 and not out.endswith('/'):
                out_path = out
            else:
                os.makedirs(out or '.', exist_ok=True)
                out_path = os.path.join(out or '.', f'{name}.txt')
            open(out_path, 'w', encoding='utf-8').write(text)
            print(f'{t}: {out_path} ({len(text)} chars, {text.count("ROW:")} rows, '
                  f'snapshot={last_updated(raw) or "unknown"})', flush=True)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)


if __name__ == '__main__':
    main()
