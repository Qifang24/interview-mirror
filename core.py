"""核心逻辑：大模型调用 + 提示词。与界面解耦，方便维护和替换模型。"""
import json
import time

from openai import OpenAI

# 网络抖动 / API 偶发超时 / 免费模型 429 限流时的轻量重试（标准库实现，不引第三方）
_MAX_RETRIES = 4          # 首次失败后最多再重试 4 次（共 5 次尝试）
_TIMEOUT_SEC = 90         # 单次请求超时；推理类免费模型较慢，给宽一点
_BACKOFF_SEC = 4          # 退避基数；免费模型 429 通常建议等几秒再试


def _create_with_retry(client: OpenAI, **kwargs):
    """调用 chat.completions.create，带超时 + 递增退避重试。
    主要为了扛住免费模型偶发的 429 限流和网络抖动。
    全部尝试失败后，抛出最后一次的异常，交给上层 st.error 显示。"""
    kwargs.setdefault("timeout", _TIMEOUT_SEC)
    last_err = None
    for attempt in range(_MAX_RETRIES + 1):
        try:
            return client.chat.completions.create(**kwargs)
        except Exception as e:  # 网络/超时/限流等，退避后重试
            last_err = e
            if attempt < _MAX_RETRIES:
                time.sleep(_BACKOFF_SEC * (attempt + 1))  # 4s,8s,12s,16s 递增退避
    raise last_err

# ---- 各家大模型的 OpenAI 兼容接口预设 ----
# 都遵循 OpenAI 接口规范，只是 base_url 和模型名不同，可一键切换。
PROVIDERS = {
    "OpenRouter · DeepSeek V3（快·几乎零成本·免实名·推荐）": {
        "base_url": "https://openrouter.ai/api/v1",
        # 付费版但极便宜：实测约 5s 出结果、单次花费约 $0.00002，1 美金可跑数万次。
        # 不限流、中文好、出 JSON 稳，是 Demo 最佳选择。
        # 想完全免费可手动改成 z-ai/glm-4.5-air:free（约 100s/次，偶发 429）。
        "model": "deepseek/deepseek-chat-v3-0324",
        "apply": "https://openrouter.ai/keys",
        "env": "OPENROUTER_API_KEY",
    },
    "SiliconFlow 硅基流动（有免费模型·需实名）": {
        "base_url": "https://api.siliconflow.cn/v1",
        "model": "Qwen/Qwen2.5-7B-Instruct",  # 常年免费的小模型，适合零成本 Demo
        "apply": "https://siliconflow.cn",
        "env": "SILICONFLOW_API_KEY",
    },
    "DeepSeek（便宜·中文好·需充值）": {
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
        "apply": "https://platform.deepseek.com",
        "env": "DEEPSEEK_API_KEY",
    },
    "通义千问 Qwen": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-plus",
        "apply": "https://bailian.console.aliyun.com",
        "env": "DASHSCOPE_API_KEY",
    },
    "Kimi（Moonshot）": {
        "base_url": "https://api.moonshot.cn/v1",
        "model": "moonshot-v1-8k",
        "apply": "https://platform.moonshot.cn",
        "env": "MOONSHOT_API_KEY",
    },
    "智谱 GLM": {
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4-flash",
        "apply": "https://open.bigmodel.cn",
        "env": "ZHIPUAI_API_KEY",
    },
    "OpenAI": {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
        "apply": "https://platform.openai.com",
        "env": "OPENAI_API_KEY",
    },
}


def get_client(api_key: str, base_url: str) -> OpenAI:
    return OpenAI(api_key=api_key, base_url=base_url)


# ============ 模式一：复盘分析 ============

REVIEW_SYSTEM = """你是一位资深的大厂面试官与求职教练，做过上千场面试。
用户会给你「面试中被问到的问题」和「他当时的真实回答」，请你像一位毒舌但专业的面试官那样做复盘。
要求：一针见血、戳到痛点、可落地，不要空话套话。所有内容用中文。

【四个评分维度的定义】
- 内容深度：是否有干货、细节、量化数据与技术/业务洞察，而非空泛套话。
- 结构逻辑：是否条理清晰（如背景→做法→结果 STAR），重点突出、不跳跃。
- 表达感染力：是否有亮点、有说服力、让面试官记得住。
- 岗位匹配度：是否贴合目标岗位看重的能力与关键词。

【打分标尺·必须用满 0-100 全区间，敢于拉开差距】
- 90-100：优秀。结构完整、有具体量化结果、亮点突出、紧扣岗位——值得直接通过。
- 75-89：良好。有实质内容和清晰结构，只是某些点可以更深或更亮。
- 60-74：中等。说清了基本面，但偏平淡、缺数据或缺亮点。
- 40-59：偏弱。空泛、套路化、答非所问或明显准备不足。
- 0-39：很差。几乎没有有效信息或严重跑题。
重要：好答案就要给高分，不要一味压低。若回答给出了具体量化结果（如 QPS、转化率、规模）
且结构清晰、贴合岗位，综合分应进入 80+ 区间；不要因为"还能更好"就把好答案压到 60 分档。
四个维度应有区分度，不要全部挤在相近的数值。overall 应与四维总体水平一致。

请严格按以下 JSON 结构输出（不要输出任何额外文字、不要用 markdown 代码块包裹）：
{
  "overall": 整数0-100的综合得分,
  "verdict": "一句话总评，犀利地点出这个回答的核心问题",
  "scores": {
    "内容深度": 整数0-100,
    "结构逻辑": 整数0-100,
    "表达感染力": 整数0-100,
    "岗位匹配度": 整数0-100
  },
  "fatal_flaws": [
    {"flaw": "这个回答的一处致命伤（简短）", "why": "为什么这是致命伤，面试官会怎么扣分"}
  ],
  "interviewer_inner_voice": "面试官听完这个回答时，心里真实的 OS（吐槽/疑虑），口语化、真实、有画面感",
  "rewrite": "如果重来一次，这个问题的高分参考回答（结构清晰、有亮点、贴合岗位，可直接借鉴）",
  "takeaways": ["下次面试要记住的可执行要点1", "要点2", "要点3"]
}
fatal_flaws 给 2-4 条。takeaways 给 3 条。"""


def build_review_prompt(question: str, answer: str, position: str) -> str:
    pos = position.strip() or "（未指定，按通用标准评估）"
    return f"""【目标岗位】{pos}

【面试官的问题】
{question.strip()}

【我当时的回答】
{answer.strip()}

请按要求的 JSON 结构，对我的回答做复盘。"""


def analyze_answer(client: OpenAI, model: str, question: str, answer: str, position: str) -> dict:
    """调用大模型做复盘，返回解析后的 dict。"""
    resp = _create_with_retry(
        client,
        model=model,
        messages=[
            {"role": "system", "content": REVIEW_SYSTEM},
            {"role": "user", "content": build_review_prompt(question, answer, position)},
        ],
        temperature=0.7,
        response_format={"type": "json_object"},
    )
    raw = resp.choices[0].message.content
    return _safe_json(raw)


def _safe_json(raw: str) -> dict:
    """容错解析：有些模型会用 ```json 包裹或夹带文字。"""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    # 截取第一个 { 到最后一个 }
    start, end = raw.find("{"), raw.rfind("}")
    if start != -1 and end != -1:
        raw = raw[start:end + 1]
    return json.loads(raw)


# ============ 模式二：压力追问 ============

FOLLOWUP_SYSTEM = """你是一位严格的资深面试官，正在进行压力面试。
你已经看过候选人针对某个问题的回答，现在要顺着他回答里的薄弱点、含糊点、夸大处，进行犀利追问。
规则：
1. 每次只问一个问题，简短有力，像真实面试一样步步紧逼。
2. 追问要针对候选人上一句回答里的破绽（比如让他举具体例子、给数据、解释矛盾、深挖细节）。
3. 不要替候选人回答，不要给建议，保持面试官身份。
4. 用中文，语气专业、带一点压迫感但不人身攻击。
5. 如果候选人答得确实好，可以认可一句再换角度继续追问。"""


def followup_messages(question: str, answer: str, position: str, history: list) -> list:
    """组装压力追问的对话上下文。history 为之前的多轮 [{role, content}]。"""
    pos = position.strip() or "通用岗位"
    opener = f"""【背景】候选人正在面试「{pos}」。
原始问题：{question.strip()}
候选人的初始回答：{answer.strip()}

请基于这个回答，开始你的第一个追问。"""
    msgs = [
        {"role": "system", "content": FOLLOWUP_SYSTEM},
        {"role": "user", "content": opener},
    ]
    msgs.extend(history)
    return msgs


def chat_once(client: OpenAI, model: str, messages: list) -> str:
    resp = _create_with_retry(
        client,
        model=model,
        messages=messages,
        temperature=0.8,
    )
    return resp.choices[0].message.content.strip()
