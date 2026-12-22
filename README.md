# Route Threshold Replay · 语义路由阈值回归检查器

我用它在修改路由阈值前回放固定候选，找出被改派、被拒绝或重新获得匹配的请求。只需候选名称和得分，可在本地保留原始查询文本。

## 快速试用

Python 3.10+，主程序与单测仅使用标准库。在仓库根目录运行

```sh
python -B replay.py queries.jsonl before.json after.json
python -B -m unittest -v
```

样例把全局阈值从 0.5 提到 0.7，同时为 help 单设 0.4。四条请求的预期结果如下。

| ID | 旧选择 | 新选择 | 原因 |
|---|---|---|---|
| q1 | sales | help | 原始分最高的 sales 未通过，help 恰好达标 |
| q2 | sales | 空 | 0.5 低于新全局阈值 |
| q3 | 空 | help | 0.4 达到新路由阈值 |
| q4 | sales | sales | 调用级阈值 0 覆盖两套配置 |

## ✨ 改进点 (My Contributions)

- `replay.py` 对一条请求只排一次序，两版规则共用候选。原始分降序排列，同分沿用输入顺序。
- 区分原始分和校准置信度。按调用级、路由级、全局的优先级应用阈值，支持 0 和恰好等于阈值的情况。
- 输出改派、拒绝、恢复与不变的计数，并为每条变化保留请求 ID 和新旧路由。`test_replay.py` 检查同分、次选、空集及错误输入。

## 数据约定

每行一个 UTF-8 JSON 对象，至少包含唯一字符串 `id` 和有序 `candidates`。可选 `threshold` 只对这次调用生效。校准示例如下。

```json
{"id":"r1","candidates":[{"name":"help","score":1.7,"confidence":0.8}]}
```

同一行要么全部提供 [0,1] 区间的 `confidence`，要么全用 `score`。传入完整候选并保留同分顺序，避免丢失次选。两份策略文件格式为 `{"global":0.7,"routes":{"help":0.4}}`。缺省全局阈值表示不设下限。取首个满足条件的路由，否则返回 null。

成功退出 0。`counts` 只列出发生过的类别，`changes` 按输入顺序返回。输入格式错误退出 2。每条请求有 R 个候选时，排序 O(R log R)，两次筛选 O(R)。此工具不重新编码、拟合校准器或判断业务正确率。

## 对照与许可

已安装兼容的 semantic-router 时，可运行 `python -B check_router.py`。脚本用固定分数和 Platt 参数在 [上游固定版本](https://github.com/aurelio-labs/semantic-router/tree/ec0bc63c5e295babf3bed6b627098b25fb6ef0d5) 的 BaseRouter 上对照 486 次首选决策，不调用模型服务。

独立实现与合成样例采用 [MIT](LICENSE) © 2026 hft25。参考 aurelio-labs/semantic-router（MIT，© 2026 Aurelio AI）的选择规则，仓库未复制上游实现。
