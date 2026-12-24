# bitznet-scan

bitznet（Bitz Net / V2board 1.7.4）付费 uuid 枚举 —— GitHub Actions 并发版。

## 工作流

`.github/workflows/scan.yml`（workflow_dispatch）：

- 5 个 matrix job 并发（shard 0..4），把 `[start,end)` 均分 5 段
- 每个 job：下载 mihomo v1.19.34 → 用 `mihomo_cfg.yaml`（1340 节点池）起代理（17990 / 控制口 19090）
- `rot_scan.py` 扫：每 `per_node` 次请求换一个 mihomo 节点（躲 Cloudflare 429），结果写 `results/shard_<n>.jsonl`
- 每 20 秒把 `results/` 提交回仓库（实时写入）；结束再提交一次

## 手动触发

```bash
curl -X POST -H "Authorization: token <GH_TOKEN>" \
  https://api.github.com/repos/oooooooo654/bitznet-scan/actions/workflows/scan.yml/dispatches \
  -d '{"ref":"main","inputs":{"minutes":"3","shards":"5","start":"10000","end":"1000000","per_node":"30"}}'
```

## 关键点

- 普通路径 `/api/v1/client/app/getConfig` 被 Cloudflare WAF 403；`harvest.py` 用 `%2f` 编码路径绕过
  （`/api/v1%2fclient%2fapp%2fgetConfig`）
- 单 IP 约 40 次后 Cloudflare 429「Just a moment...」→ 必须节点轮换（`rot_scan.py`）
- 档位按节点数：`nodes>=70 → 1T`，`30<=nodes<70 → 400G`，`nodes<30 → 80G`（`merge.py`）
