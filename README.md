# 🪞 面试复盘镜（AI Interview Mirror）

> 智联招聘首届全国 AI 创新大赛 · **赛道一（AI + 求职）** 参赛作品

**一句话**：面试完总在懊悔「那句话当时该这么答」？把你被问的问题和当时的真实回答喂进来，AI 像一位毒舌资深面试官一样帮你**复盘那场已经结束的面试**——指出致命伤、还原面试官内心 OS、给出高分重写版，还能开启**压力追问**模拟。

## 💡 创意点（为什么不一样）

市面上的 AI 求职工具都在做「模拟未来的面试」或「改简历」。本作品反其道而行——**复盘过去那场失败的面试**，这个角度几乎没人做，却是每个求职者最真实的痛点。

## ✨ 功能

1. **📋 复盘分析**：输入「问题 + 你的回答 + 目标岗位」，输出
   - 综合评分 + 四维能力雷达图（带顶点数值、配色随分数变化）
   - 🔴 致命伤逐条剖析
   - 🧠 面试官的内心 OS（真实吐槽，有画面感）
   - ✨ 「如果重来一次」高分参考答案
   - 📌 下次可执行要点
2. **🔥 压力追问**：AI 面试官顺着你回答里的破绽层层紧逼，模拟真实压力面。
3. **📈 成长档案**：本地自动记录每次复盘，画出综合分趋势与四维能力变化曲线，并定位你的最弱维度。把一次性工具变成可追踪的成长闭环。

### 🎯 评分维度与标尺

四维雷达图与综合分均由大模型按统一标尺给出：

| 维度 | 看什么 |
|------|--------|
| 内容深度 | 有没有干货、细节、量化数据，而非空泛套话 |
| 结构逻辑 | 是否条理清晰（背景→做法→结果 STAR） |
| 表达感染力 | 有没有亮点、说服力，让面试官记得住 |
| 岗位匹配度 | 是否贴合目标岗位看重的能力与关键词 |

打分用满 0–100 区间：90+ 优秀 / 75–89 良好 / 60–74 中等 / 40–59 偏弱 / 0–39 很差，敢于拉开差距（如给出具体量化结果且贴合岗位的回答会进入 80+）。

## 🚀 本地运行

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

> 若 `streamlit` 命令未注册到 PATH，用 `python -m streamlit run app.py` 即可，二者等价。

### 配置 API Key（任选其一）

应用按 **secrets → 环境变量 → 页面输入框** 的顺序自动查找 key，配好后页面不再显示任何模型设置：

- **环境变量（推荐）**：设置当前模型对应的环境变量，如 OpenRouter：
  ```powershell
  # Windows PowerShell，持久生效（重开终端后自动读取）
  [Environment]::SetEnvironmentVariable("OPENROUTER_API_KEY","你的-key","User")
  ```
- **secrets 文件**：复制模板并填入 key
  ```bash
  copy .streamlit\secrets.toml.example .streamlit\secrets.toml   # Windows
  ```
- **页面手填**：若以上都没配，页面会自动弹出一个输入框让你临时填入。

## ☁️ 部署到 Streamlit Cloud

1. 把本项目推到一个 GitHub 仓库（`secrets.toml` 已在 `.gitignore` 中，不会泄露）。
2. 打开 https://share.streamlit.io → New app → 选你的仓库，主文件填 `app.py`。
3. 在 **App settings → Secrets** 里粘贴：
   ```toml
   API_KEY = "你的-API-KEY"
   ```
4. Deploy，几分钟后即可拿到公开访问链接（适合大赛提交 + 演示）。

## 🔌 支持的大模型

代码用 OpenAI 兼容接口，侧边栏一键切换；每家都标注了对应的环境变量名，应用会自动读取：

| 选项 | 默认模型 | 特点 |
|------|----------|------|
| **OpenRouter · DeepSeek V3**（默认推荐） | `deepseek/deepseek-chat-v3-0324` | 快（约 5–20s）、几乎零成本（1 美金可跑数万次）、免国内实名 |
| DeepSeek | `deepseek-chat` | 便宜、中文好，需充值 |
| 通义千问 Qwen / Kimi / 智谱 GLM / OpenAI | — | 侧边栏可切换，填对应 key 即可 |

> 想完全免费可把 OpenRouter 模型名手动改成 `z-ai/glm-4.5-air:free`（约 100s/次，偶发限流）。
> 免费模型偶发 429 限流已由内置自动重试兜底。

## 🗂️ 项目结构

```
interview-mirror/
├── app.py          # Streamlit 界面（动态渐变 UI + 三个标签页 + 各类图表）
├── core.py         # 大模型调用 + 提示词 + 自动重试（与界面解耦）
├── store.py        # 成长档案：复盘历史的本地存取与汇总
├── requirements.txt
├── README.md
├── data/           # 自动生成的历史记录（已 gitignore）
└── .streamlit/
    ├── config.toml            # 主题
    └── secrets.toml.example   # 密钥模板
```
