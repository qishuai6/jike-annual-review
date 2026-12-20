#!/usr/bin/env python3
"""Aggregate raw Jike posts JSON into annual review stats (UTC+8)."""

import argparse
import datetime
import json
from collections import Counter

DEFAULT_KEYWORDS = [
    "AI", "Claude", "Codex", "Cursor", "Vibe", "Agent", "Skill", "MCP", "GPT", "Gemini",
    "投资", "股票", "基金", "定投", "纳指", "黄金", "亏", "赚",
    "产品", "设计", "UX", "交互", "App", "网站", "代码", "编程", "GitHub", "开源",
    "女儿", "老婆", "宝宝", "娃", "家人", "北京", "郑州", "工资", "自由", "35",
    "书", "读书", "写作", "公众号", "小红书", "视频", "即刻", "跑步", "运动", "焦虑", "开心",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze Jike annual posts JSON.")
    parser.add_argument("--input", required=True, help="Path to raw Jike JSON from fetch_jike.js")
    parser.add_argument("--year", type=int, required=True, help="Target calendar year (UTC+8)")
    parser.add_argument("--output", required=True, help="Path to write aggregated stats JSON")
    parser.add_argument(
        "--keywords",
        default="",
        help="Optional comma-separated keywords overriding the default list",
    )
    return parser.parse_args()


def compute_max_streak(dates):
    if not dates:
        return 0, None, None
    max_len = cur_len = 0
    best_start = best_end = cur_start = prev = None
    for d in dates:
        if prev and (d - prev).days == 1:
            cur_len += 1
        else:
            cur_len = 1
            cur_start = d
        if cur_len > max_len:
            max_len = cur_len
            best_start = cur_start
            best_end = d
        prev = d
    return max_len, str(best_start), str(best_end)


def main() -> None:
    args = parse_args()
    tz = datetime.timezone(datetime.timedelta(hours=8))

    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)

    posts = []
    for item in data.get("posts", []):
        ts = item.get("createdAt")
        if not ts:
            continue
        dt = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(tz)
        if dt.year == args.year:
            row = dict(item)
            row["_dt"] = dt
            posts.append(row)

    if not posts:
        raise SystemExit(f"No posts found for year {args.year}.")

    posts.sort(key=lambda x: x["_dt"])
    orig = [p for p in posts if p.get("type") == "ORIGINAL_POST"]
    reposts = len(posts) - len(orig)

    total_likes = sum(p.get("likeCount", 0) for p in posts)
    total_comments = sum(p.get("commentCount", 0) for p in posts)
    total_reposts = sum(p.get("repostCount", 0) for p in posts)
    total_shares = sum(p.get("shareCount", 0) for p in posts)
    total_pics = sum(p.get("picturesCount", 0) for p in posts)
    total_chars = sum(len(p.get("content") or "") for p in orig)
    avg_chars = round(total_chars / len(orig), 1) if orig else 0.0

    days = sorted({p["_dt"].date() for p in posts})
    year_start = datetime.date(args.year, 1, 1)
    latest_date = days[-1]
    days_elapsed = (latest_date - year_start).days + 1
    active_pct = round(len(days) / days_elapsed * 100, 1) if days_elapsed > 0 else 0.0
    max_streak, streak_start, streak_end = compute_max_streak(days)

    monthly_posts = [0] * 12
    monthly_likes = [0] * 12
    hourly = [0] * 24
    weekday_count = 0
    weekend_count = 0
    topics = Counter()

    for p in posts:
        dt = p["_dt"]
        monthly_posts[dt.month - 1] += 1
        monthly_likes[dt.month - 1] += p.get("likeCount", 0)
        hourly[dt.hour] += 1
        if dt.weekday() < 5:
            weekday_count += 1
        else:
            weekend_count += 1
        t = p.get("topic")
        topics[t["content"] if t and t.get("content") else "无圈子"] += 1

    keywords = (
        [k.strip() for k in args.keywords.split(",") if k.strip()]
        if args.keywords.strip()
        else DEFAULT_KEYWORDS
    )
    kw_counts = []
    for kw in keywords:
        cnt = sum(1 for p in orig if kw.lower() in (p.get("content") or "").lower())
        if cnt > 0:
            kw_counts.append([kw, cnt])
    kw_counts.sort(key=lambda x: (-x[1], x[0]))

    def pack_post(p):
        t = p.get("topic")
        return {
            "date": p["_dt"].strftime("%Y-%m-%d"),
            "shortDate": p["_dt"].strftime("%m.%d"),
            "topic": t["content"] if t and t.get("content") else "无圈子",
            "likes": p.get("likeCount", 0),
            "comments": p.get("commentCount", 0),
            "reposts": p.get("repostCount", 0),
            "shares": p.get("shareCount", 0),
            "contentPreview": (p.get("content") or "").strip()[:280],
        }

    top_liked = [pack_post(p) for p in sorted(posts, key=lambda x: x.get("likeCount", 0), reverse=True)[:6]]
    top_commented = pack_post(max(posts, key=lambda x: x.get("commentCount", 0)))

    profile = data.get("profile", {})
    lifetime_liked = (profile.get("statsCount") or {}).get("liked") or 0
    liked_share_pct = round(total_likes / lifetime_liked * 100, 1) if lifetime_liked > 0 else None

    result = {
        "year": args.year,
        "dateRange": {
            "start": f"{args.year}.01.01",
            "latestPost": latest_date.strftime("%Y-%m-%d"),
            "daysElapsed": days_elapsed,
        },
        "profile": {
            "username": profile.get("username"),
            "screenName": profile.get("screenName"),
            "statsCount": profile.get("statsCount"),
            "createdAt": profile.get("createdAt"),
        },
        "summary": {
            "totalPosts": len(posts),
            "originalPosts": len(orig),
            "repostPosts": reposts,
            "totalChars": total_chars,
            "avgChars": avg_chars,
            "totalLikes": total_likes,
            "likedShareOfLifetimePct": liked_share_pct,
            "totalComments": total_comments,
            "totalReposts": total_reposts,
            "totalShares": total_shares,
            "totalPictures": total_pics,
            "activeDays": len(days),
            "activePct": active_pct,
            "maxStreak": max_streak,
            "streakStart": streak_start,
            "streakEnd": streak_end,
            "weekdayPosts": weekday_count,
            "weekendPosts": weekend_count,
        },
        "monthlyPosts": monthly_posts,
        "monthlyLikes": monthly_likes,
        "hourly": hourly,
        "topCircles": [[name, cnt] for name, cnt in topics.most_common(10)],
        "keywords": kw_counts[:30],
        "topLiked": top_liked,
        "topCommented": top_commented,
        "firstPost": pack_post(posts[0]),
        "lastPost": pack_post(posts[-1]),
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(
        json.dumps(
            {
                "output": args.output,
                "year": args.year,
                "totalPosts": result["summary"]["totalPosts"],
                "originalPosts": result["summary"]["originalPosts"],
                "totalLikes": result["summary"]["totalLikes"],
                "activeDays": result["summary"]["activeDays"],
                "maxStreak": result["summary"]["maxStreak"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
