// Run via: ego-browser nodejs
// Replace __TARGET_USERNAME__, __TARGET_YEAR__, and __OUTPUT_JSON__ before running.

const TARGET_USERNAME = "__TARGET_USERNAME__";
const TARGET_YEAR = Number("__TARGET_YEAR__");
const OUTPUT_JSON = "__OUTPUT_JSON__";

const fs = await import("node:fs/promises");
const taskName = `jike annual ${TARGET_YEAR}`;
const cutoffIso = `${TARGET_YEAR - 1}-12-20T00:00:00.000Z`;
const profileUrl = `https://web.okjike.com/u/${TARGET_USERNAME}`;

const task = await createTaskSpace(taskName);
const page = task.page("p1");
await page.goto(profileUrl);
await page.waitForTimeout(3000);

const result = await page.evaluate(
  async ({ username, cutoff }) => {
    const token = localStorage.getItem("JK_ACCESS_TOKEN");
    if (!token) {
      return { error: "未检测到 JK_ACCESS_TOKEN，请先在 ego lite 中登录 web.okjike.com" };
    }
    const headers = {
      "x-jike-access-token": token,
      "Content-Type": "application/json",
    };

    const pRes = await fetch(
      `https://api.ruguoapp.com/1.0/users/profile?username=${encodeURIComponent(username)}`,
      { headers }
    );
    if (pRes.status !== 200) {
      return { error: `users/profile HTTP ${pRes.status}` };
    }
    const profileJson = await pRes.json();

    const all = [];
    const seen = new Set();
    let loadMoreKey;
    let pages = 0;
    let reachedCutoff = false;
    const maxPages = 100;

    while (pages < maxPages) {
      pages += 1;
      const body = { username, limit: 20 };
      if (loadMoreKey) body.loadMoreKey = loadMoreKey;

      const uRes = await fetch("https://api.ruguoapp.com/1.0/personalUpdate/single", {
        method: "POST",
        headers,
        body: JSON.stringify(body),
      });
      if (uRes.status !== 200) {
        return { error: `personalUpdate/single HTTP ${uRes.status}`, pages, fetched: all.length };
      }

      const json = await uRes.json();
      const items = json.data || [];
      if (items.length === 0) break;

      let nonPinnedCount = 0;
      let olderThanCutoff = 0;
      for (const item of items) {
        const id = item.id || `${item.type}:${item.createdAt}:${item.actionTime || ""}`;
        if (!seen.has(id)) {
          seen.add(id);
          all.push({
            id: item.id,
            type: item.type,
            content: item.content || "",
            createdAt: item.createdAt,
            actionTime: item.actionTime,
            likeCount: item.likeCount || 0,
            commentCount: item.commentCount || 0,
            repostCount: item.repostCount || 0,
            shareCount: item.shareCount || 0,
            topic: item.topic ? { id: item.topic.id, content: item.topic.content } : null,
            picturesCount: Array.isArray(item.pictures) ? item.pictures.length : 0,
            isFeatured: Boolean(item.isFeatured),
            withAIGC: Boolean(item.withAIGC),
            pinned: Boolean(item.pinned?.personalUpdate),
            linkTitle: item.linkInfo?.title || null,
            linkUrl: item.linkInfo?.originalLinkUrl || item.linkInfo?.linkUrl || null,
          });
        }
        if (!item.pinned?.personalUpdate) {
          nonPinnedCount += 1;
          if (item.createdAt && item.createdAt < cutoff) {
            olderThanCutoff += 1;
          }
        }
      }

      if (nonPinnedCount > 0 && olderThanCutoff === nonPinnedCount) {
        reachedCutoff = true;
        break;
      }
      loadMoreKey = json.loadMoreKey;
      if (!loadMoreKey) break;
      await new Promise((r) => setTimeout(r, 120));
    }

    const user = profileJson?.user || {};
    return {
      pages,
      reachedCutoff,
      totalFetched: all.length,
      profile: {
        username: user.username,
        screenName: user.screenName,
        briefIntro: user.briefIntro,
        statsCount: user.statsCount,
        createdAt: user.createdAt,
      },
      posts: all,
    };
  },
  { username: TARGET_USERNAME, cutoff: cutoffIso }
);

await task.finish({ keep: [] });

if (result.error) {
  console.error(JSON.stringify(result, null, 2));
  throw new Error(result.error);
}

await fs.writeFile(OUTPUT_JSON, JSON.stringify(result, null, 2), "utf8");
console.log(
  JSON.stringify(
    {
      output: OUTPUT_JSON,
      screenName: result.profile?.screenName,
      pages: result.pages,
      reachedCutoff: result.reachedCutoff,
      totalFetched: result.totalFetched,
    },
    null,
    2
  )
);
