# Nova 每日采集说明（给 Nova 看的）

你每天负责从 Evan 的 7 个创作者中心**读取**数据，写成一份 JSON 快照推到这个仓库。
GitHub Actions 会自动汇总，阿里云上的看板随后更新，你再把日报推给 Evan。

## 铁律

- **只读。** 不发布、不删除、不改任何内容，不回复评论，不点任何“确认/提交”类按钮。
- 两个抖音号、两个快手号各用**单独的浏览器配置（profile）**登录，不要在同一个窗口里切号，避免串号。
- 某个号登录失效或页面打不开，不要硬试，把它记成 `login_expired` / `error`，其余照常采，最后在日报里提醒 Evan 扫码。

## 时间

每天 **纽约时间 8:00**（北京时间 21:00 或 20:00），此时各平台“昨日数据”都已出完。

## 1. 采集（7 个账号）

| id | 平台 | 入口 | 账号层要读的 | 作品层要读的 |
|---|---|---|---|---|
| douyin-1 / douyin-2 | 抖音 | creator.douyin.com → 数据中心 / 内容管理 | 粉丝总数、昨日净增粉、昨日播放、总获赞 | 播放、点赞、评论、分享、收藏、完播率、平均播放时长、涨粉 |
| kuaishou-1 / kuaishou-2 | 快手 | cp.kuaishou.com → 数据中心 / 作品管理 | 粉丝总数、昨日净增粉、昨日播放 | 播放、点赞、评论、分享、收藏、完播率 |
| bilibili | B站 | member.bilibili.com → 数据中心 / 稿件管理 | 粉丝、昨日净增粉、昨日播放 | 播放、点赞、评论、分享、收藏；投币、弹幕放进 `extra` |
| channels | 视频号 | channels.weixin.qq.com → 数据中心 / 内容管理 | 关注者、昨日净增、昨日播放 | 播放、点赞、评论、转发、收藏（“推荐”放进 extra） |
| mp | 公众号 | mp.weixin.qq.com → 数据（用户分析 / 内容分析） | 总用户数、昨日净增、昨日阅读 | 阅读→`views`、点赞、评论、分享、“在看”放进 extra |

作品范围：**最近 30 天发布的全部作品**（不够就取最近 30 条）。
视频号和公众号是微信扫码登录，会话较短，失效了就标 `login_expired`。

## 2. 写快照

文件：`data/snapshots/YYYY-MM-DD.json`（日期 = 北京时间的“今天”）。同一天重跑就覆盖。

```json
{
  "date": "2026-12-07",
  "collected_at": "2026-12-07T21:05:00+08:00",
  "accounts": [
    {
      "id": "douyin-1",
      "platform": "douyin",
      "name": "账号昵称",
      "status": "ok",
      "followers": 18234,
      "total_likes": 302100,
      "works_count": 86,
      "yesterday": { "views": 12400, "new_followers_net": 56, "likes": 800, "comments": 41, "shares": 30 },
      "works": [
        {
          "id": "平台作品ID（没有就用作品链接）",
          "title": "作品标题",
          "url": "作品链接",
          "published_at": "2026-12-05",
          "views": 8800, "likes": 420, "comments": 31, "shares": 22, "favorites": 60,
          "completion_rate": 0.32,
          "avg_watch_seconds": 11.5,
          "new_followers": 40,
          "extra": { "投币": 12, "弹幕": 5 }
        }
      ]
    },
    { "id": "mp", "platform": "mp", "status": "login_expired", "note": "需要扫码" }
  ]
}
```

规则：
- 数字尽量写**纯整数**（“1.2万”写成 12000）；读不到的字段直接省略，不要写 0。
- `completion_rate` 写小数（32% → 0.32）。
- `id` 必须是上表 7 个之一；作品 `id` 每天保持一致（用于算昨日涨幅）。
- 同一条内容发在多个平台，标题尽量一致就能自动配对；配不上时可以给它们加同一个 `"content_key"`。

## 3. 推送

**先 `git pull`**（GitHub Actions 每天都会往仓库里提交汇总结果，不先拉就会推送失败），然后再提交并推到 `main`，提交信息：`data: YYYY-MM-DD snapshot`。
数字可以照页面原样写（“1.2万”“32%”这种汇总脚本也认），但最好还是写成纯数字。

## 4. 日报

推送后等约 1–2 分钟，Actions 会生成 `reports/latest.md`（标题里的日期要等于今天，没变就再等一会儿）。
把它的内容原样推给 Evan（如果 Actions 失败了，就在 Nova 自己的电脑上运行 `python3 scripts/build.py`，再推送一次），有“登录失效”的账号在最前面单独提醒一句。
