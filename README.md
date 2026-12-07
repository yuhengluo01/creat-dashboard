# 创作者数据看板

7 个账号（抖音×2、快手×2、B站、视频号、公众号）的粉丝、作品和流量都在这一页里看，muse 每天早上推一份日报。

```
Nova 云电脑 ──读创作者中心──▶ data/snapshots/日期.json ──push──▶ GitHub
                                                         │ Actions 跑 scripts/build.py
                                                         ▼
                              data/dashboard.json + reports/latest.md
                                     │ 阿里云每 10 分钟 git pull      │ Nova 读取
                                     ▼                               ▼
                              看板 index.html                   推送日报给 Evan
```

## 上线步骤

1. **给阿里云服务器读权限（仓库是私有的）**：以 root 身份运行 `ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N ""`，然后把 `cat ~/.ssh/id_ed25519.pub` 的输出添加到仓库的 Settings → Deploy keys（不用勾选写权限）。
2. **部署**（root）：
   ```bash
   git clone git@github.com:yuhengluo01/creator-dashboard.git /var/www/creator-dashboard
   bash /var/www/creator-dashboard/deploy/setup.sh 用户名 密码
   ```
   最后到阿里云安全组里放行 8088 端口。
3. **把 `NOVA.md` 交给 Nova**，让 Nova 在云电脑上分别登录 7 个后台，并建立“每天纽约时间 8:00”的定时任务。
4. 在 `config.json` 里把账号名改成你的真实昵称（可选，Nova 采集时也会写进去）。

在 Nova 推送第一份真实快照之前，看板显示的都是**演示数据**（顶部有黄色提示条）。

## 文件

| 路径 | 作用 |
|---|---|
| `index.html` + `vendor/echarts.min.js` | 看板页面（纯静态，图表库已打包在本地，国内也能打开） |
| `config.json` | 7 个账号编号和日报阈值（爆款、掉粉） |
| `NOVA.md` | Nova 的采集说明和快照格式 |
| `scripts/build.py` | 汇总快照 → `data/dashboard.json` 和日报 |
| `scripts/make_demo.py` | 生成演示数据（`python3 scripts/make_demo.py && python3 scripts/build.py --demo`） |
| `deploy/setup.sh` | 阿里云一键部署：nginx、密码保护、定时拉取 |

## 注意

- 阿里云（国内）访问 GitHub 偶尔会超时，定时任务会自己重试。如果一直拉不下来，可以把仓库镜像到 Gitee，再把 setup.sh 里的仓库地址换成 Gitee 的。
- 视频号和公众号用微信扫码登录，掉线比较勤。掉线后日报会提醒你，按 Nova 的提示扫一下码就行。
