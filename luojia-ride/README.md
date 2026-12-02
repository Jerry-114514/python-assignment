# 珞珈骑迹配套代码

## Python 模型训练与预测

模型的训练核心是 Python + NumPy，实现全连接 ReLU 网络、MSE、反向传播和 Adam。浏览器里的预测使用 JavaScript 读取同一份权重。现在也提供 Python 独立预测入口。

| 文件 | 用途 |
|---|---|
| train_forecast.py | 原始行程清洗、按天聚合、DNN 训练、按日期评估并导出权重 |
| predict_forecast.py | Python 推理，输出预测 CSV 和趋势图 |
| models/ride_dnn.json | 已训练权重、标准化参数和各预测跨度的测试指标 |
| forecast-ui.js | 网页预测逻辑 |
| retiehe/index.html | 可直接打开或上传热铁盒的完整网页，已内嵌权重 |
| dist/index.html | 本地账号服务使用的网页 |

建议使用 Python 3.11 或更新版本。在本目录运行

```powershell
python -m pip install -r requirements.txt
python predict_forecast.py --days 3
python predict_forecast.py --history "120,132,127,138,145,149,153" --days 7
```

默认命令使用权重文件附带的 30 天生成数据样例。结果存入 output/predictions.csv 和 output/trend.png。预测天数支持 1–30，历史输入支持 7–181 个非负整数。模型每步使用最近 7 天，长期预测按日递推。

CSV 输入时，文件需有 count 列，每行一天，按从早到晚排列。

```powershell
python predict_forecast.py --csv daily_counts.csv --days 3
```

重新训练时，将原始 raw.rar 解压到 .local-data/training，使月度压缩 CSV 位于 .local-data/training/raw/。然后运行

```powershell
python train_forecast.py
```

训练脚本针对已提供的 2026 年 1–6 月数据，按其固定日期区间处理。1–4 月用于训练，5 月选择模型，6 月留出测试。重新训练会更新 models/ride_dnn.json，网页中的内嵌权重需同步更新后才能使用新的模型。

测试文件含生成记录。参考评分为 max(0, 1−WAPE)×100%，具体结果在模型 JSON 中。默认 3 天跨度评分约 81.2%，平均误差约 10.1 人次，适用于这批留出测试数据的评价。

## 本地账号测试版

需要 Node.js 24。在此目录运行：

```powershell
node build.mjs
node local.mjs
```

用普通浏览器打开 http://127.0.0.1:8787 ，点击右上角的「账号与登录」，选择「邮箱登录」。输入邮箱后，在启动终端查看一次性验证码。验证成功后可设置用户名和至少 12 个字符的密码。下次登录可直接使用邮箱和密码。更改密码需要先重新验证邮箱。

普通用户从 `luoqier_4` 起按注册顺序编号。测试用所有者邮箱为 `owner@luojia.test`，对应 `luoqier_0`。可在首次注册前设置 `OWNER_EMAIL` 为自己的邮箱。其余三个开发者名额通过 `DEVELOPER_1_EMAIL`、`DEVELOPER_2_EMAIL`、`DEVELOPER_3_EMAIL` 预先绑定。请用测试密码。

本地数据库存放在 `.local-data/`，不会提交。用户名和密码哈希跨重启保留，登录会话和验证码在重启后失效。这个测试版只监听本机，验证码由本机终端展示。正式上线需要接入真实邮件验证和线上账号存储。
