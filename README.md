# Rakuten Store Hunter

乐天市场（Rakuten Ichiba）店铺活跃度分析工具。
自动收集店铺数据，识别可能正在退出平台的店铺，并导出联系信息。

## 功能

- 自动搜索乐天市场店铺列表
- 分析每家店铺的活跃度指标：
  - 商品数量
  - 最后更新时间
  - 评价数量与评分
  - 是否有优惠券活动
- 按不活跃度评分排序
- 导出 CSV / Excel 结果文件

## 安装

```bash
pip install -r requirements.txt
```

## 配置（可选）

复制 `.env.example` 为 `.env`，填入乐天 API Key（可选，提升数据质量）：

```
RAKUTEN_APP_ID=your_key_here
```

> 免费申请地址：https://webservice.rakuten.co.jp/

## 使用

```bash
# 基本运行（爬虫模式，最多 500 家店）
python main.py

# 限制收集数量
python main.py --max 100

# 使用官方 API（需要配置 RAKUTEN_APP_ID）
python main.py --api

# 快速模式（不抓取详情页）
python main.py --no-enrich
```

## 输出

结果保存在 `output/` 目录：

| 文件 | 内容 |
|------|------|
| `rakuten_stores_YYYYMMDD.csv` | 全部店铺数据 |
| `rakuten_stores_YYYYMMDD.xlsx` | Excel 格式 |
| `FLAGGED_stores_YYYYMMDD.csv` | 仅不活跃店铺 |

## 不活跃评分标准

| 指标 | 分值 |
|------|------|
| 90天内无新评价 | 30 |
| 最后更新超过6个月 | 25 |
| 商品数量少于10件 | 20 |
| 评分低于3.5 | 15 |
| 无优惠券活动 | 10 |

评分 ≥ 40 的店铺会被标记为"可能退出"。
